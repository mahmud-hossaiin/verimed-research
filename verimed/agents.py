"""The four agents: Planner, Searcher, Writer, Verifier (+ abstention)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .llm import LLM
from .search import EuropePMC, Paper
from .verifier import CONTRADICTED, NEI, SUPPORTED, Verdict, Verifier

STOPWORDS = set(
    """a an the of in on for to and or with without by is are was were be been does do did
    what which who whom how why when where whether than that this these those it its as at
    from into about any can could should would may might effect effects role patients
    people adults""".split()
)


def keywords(question: str, max_terms: int = 6) -> str:
    words = re.findall(r"[A-Za-z0-9\-]+", question)
    terms = [w for w in words if w.lower() not in STOPWORDS and len(w) > 2]
    return " ".join(terms[:max_terms])


# ---------------------------------------------------------------- Planner
PLANNER_SYSTEM = (
    "You plan literature searches for biomedical questions. "
    "Return only search queries, one per line, no numbering, no explanations. "
    "Each query is 2 to 6 keywords suitable for PubMed."
)


class Planner:
    def __init__(self, llm: LLM | None, max_queries: int = 3):
        self.llm = llm
        self.max_queries = max_queries

    def plan(self, question: str) -> list[str]:
        base = keywords(question)
        if self.llm is None:
            return [base]
        raw = self.llm.generate(
            PLANNER_SYSTEM,
            f"Question: {question}\nWrite up to {self.max_queries} PubMed search queries "
            "that together cover the question.",
            max_tokens=200,
        )
        queries = []
        for line in raw.splitlines():
            q = re.sub(r"^[\s\-\*\d\.\)]+", "", line).strip().strip('"')
            if 1 < len(q.split()) <= 10 and q not in queries:
                queries.append(q)
        merged = [base] + [q for q in queries if q.lower() != base.lower()]
        return merged[: self.max_queries]


# ---------------------------------------------------------------- Searcher
class Searcher:
    def __init__(self, client: EuropePMC, per_query: int = 5):
        self.client = client
        self.per_query = per_query

    def search(self, queries: list[str]) -> list[Paper]:
        seen: dict[str, Paper] = {}
        for q in queries:
            hits = self.client.search(q, self.per_query)
            # Back off to fewer terms when a query is too narrow.
            terms = q.split()
            while not hits and len(terms) > 2:
                terms = terms[:-1]
                hits = self.client.search(" ".join(terms), self.per_query)
            for p in hits:
                seen.setdefault(p.pmid, p)
        return list(seen.values())


# ---------------------------------------------------------------- Writer
WRITER_SYSTEM = (
    "You write evidence summaries for biomedical questions using ONLY the sources given. "
    "Write 3 to 6 short factual sentences. Each sentence makes one claim and ends with "
    "exactly one citation in the form [PMID:12345678] naming the source that states it. "
    "Do not add facts that are not in the sources. One sentence per line."
)


PER_SOURCE_SYSTEM = (
    "Read one biomedical abstract and state, in ONE sentence, the main finding of that "
    "abstract that is relevant to the question. Use only what the abstract says. "
    "If the abstract is not relevant to the question, reply with the single word IRRELEVANT."
)


@dataclass
class Claim:
    text: str
    pmid: str
    verdict: Verdict | None = None
    final_pmid: str | None = None  # after re-attribution
    status: str = "pending"  # kept | recited | dropped | contradicted


CITE = re.compile(r"[\[\(]\s*(?:PMID|PubMed)?\s*:?\s*(\d{6,9})(?:\s*[,;]\s*(?:PMID)?\s*:?\s*\d{6,9})*\s*[\]\)]", re.IGNORECASE)


def parse_claims(text: str) -> list[Claim]:
    claims = []
    for line in re.split(r"\n+|(?<=[\]\)])\s+(?=[A-Z])", text):
        m = CITE.search(line)
        if not m:
            continue
        sent = CITE.sub("", line)
        sent = re.sub(r"^[\s\-\*\d\.\)]+", "", sent).strip().rstrip(" .") + "."
        if len(sent) > 15:
            claims.append(Claim(sent, m.group(1)))
    return claims


CONCLUSION = re.compile(r"\b(conclusion|conclude|suggest|indicate|show|demonstrat|associated|reduc|increas|improv)", re.I)


class Writer:
    def __init__(self, llm: LLM | None, max_sources: int = 8):
        self.llm = llm
        self.max_sources = max_sources
        self.last_raw = ""

    def write(self, question: str, papers: list[Paper]) -> list[Claim]:
        papers = papers[: self.max_sources]
        if self.llm is None:
            return self._extractive(papers)
        sources = "\n\n".join(
            f"[PMID:{p.pmid}] {p.title} ({p.year})\n{p.abstract[:1500]}" for p in papers
        )
        raw = self.llm.generate(WRITER_SYSTEM, f"Question: {question}\n\nSources:\n{sources}", 800)
        self.last_raw = raw
        claims = parse_claims(raw)
        if len(claims) < 2:
            # Small models often forget the citation format. Fall back to
            # per-source summaries, where the citation is attached by code.
            claims = self._per_source(question, papers)
        return claims

    def _per_source(self, question: str, papers: list[Paper]) -> list[Claim]:
        claims = []
        for p in papers:
            out = self.llm.generate(
                PER_SOURCE_SYSTEM,
                f"Question: {question}\n\nAbstract ({p.title}):\n{p.abstract[:1500]}",
                max_tokens=80,
            ).strip()
            first = out.splitlines()[0].strip() if out else ""
            if first and not first.upper().startswith("IRRELEVANT") and len(first) > 15:
                claims.append(Claim(first.rstrip(" .") + ".", p.pmid))
        return claims

    @staticmethod
    def _extractive(papers: list[Paper]) -> list[Claim]:
        """No-LLM mode: quote each abstract's main finding sentence."""
        claims = []
        for p in papers:
            sents = p.sentences
            cands = [s for s in sents[-3:] if CONCLUSION.search(s)] or sents[-1:]
            if cands:
                text = re.sub(r"^(CONCLUSIONS?|Conclusions?)\s*:?\s*", "", cands[-1])
                claims.append(Claim(text, p.pmid))
        return claims


# ---------------------------------------------------------------- Verifier agent
@dataclass
class VerificationResult:
    claims: list[Claim] = field(default_factory=list)

    @property
    def kept(self) -> list[Claim]:
        return [c for c in self.claims if c.status in ("kept", "recited")]


class VerifierAgent:
    """Checks every claim against its cited abstract. If the cited paper does not
    support it, tries the other retrieved papers (re-attribution). Claims no
    source supports are dropped; contradicted claims are flagged."""

    def __init__(self, verifier: Verifier, reattribute: bool = True, reattribute_threshold: float = 0.7):
        self.verifier = verifier
        self.reattribute = reattribute
        # Searching every other source for support is a multiple-comparison
        # problem, so re-citing needs stronger evidence than the original check.
        self.reattribute_threshold = reattribute_threshold

    def run(self, claims: list[Claim], papers: list[Paper]) -> VerificationResult:
        by_id = {p.pmid: p for p in papers}
        for c in claims:
            src = by_id.get(c.pmid)
            v = self.verifier.verify(c.text, src.sentences, src.title) if src else Verdict(NEI, 0, 0, "", -1)
            c.verdict = v
            if v.label == SUPPORTED:
                c.status, c.final_pmid = "kept", c.pmid
                continue
            if self.reattribute:
                best = None
                for p in papers:
                    if p.pmid == c.pmid:
                        continue
                    alt = self.verifier.verify(c.text, p.sentences, p.title)
                    if alt.label == SUPPORTED and alt.p_support >= self.reattribute_threshold and (best is None or alt.p_support > best[1].p_support):
                        best = (p.pmid, alt)
                if best:
                    c.status, c.final_pmid, c.verdict = "recited", best[0], best[1]
                    continue
            c.status = "contradicted" if v.label == CONTRADICTED else "dropped"
        return VerificationResult(claims)
