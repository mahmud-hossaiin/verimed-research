"""Orchestrates the agents and produces an auditable report."""
from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field

from .agents import Planner, Searcher, VerifierAgent, Writer
from .agents import Claim
from .config import Settings
from .llm import make_llm
from .search import EuropePMC, Paper
from .verifier import HFNLIScorer, Verifier


@dataclass
class Report:
    question: str
    queries: list[str]
    papers: list[Paper]
    claims: list[Claim]
    abstained: bool
    llm_name: str
    nli_model: str
    seconds: float
    trace: list[str] = field(default_factory=list)

    @property
    def kept(self):
        return [c for c in self.claims if c.status in ("kept", "recited")]


class DeepResearchAgent:
    def __init__(self, settings: Settings | None = None, llm=None, scorer=None, search_client=None):
        self.s = settings or Settings()
        if llm is None and self.s.llm_provider != "extractive":
            llm = make_llm(self.s.llm_provider, self.s.resolved_model())
        self.llm = llm
        scorer = scorer or HFNLIScorer(self.s.nli_model)
        self.planner = Planner(llm, self.s.max_subquestions)
        self.searcher = Searcher(search_client or EuropePMC(), self.s.papers_per_query)
        self.writer = Writer(llm)
        self.verifier = VerifierAgent(
            Verifier(scorer, self.s.support_threshold, self.s.contradict_threshold),
            reattribute_threshold=self.s.reattribute_threshold,
        )

    def run(self, question: str) -> Report:
        t0 = time.time()
        trace = []

        def log(msg):
            trace.append(msg)
            print(msg, file=sys.stderr, flush=True)
        queries = self.planner.plan(question)
        log(f"Planner: {len(queries)} queries: {queries}")
        papers = self.searcher.search(queries)
        log(f"Searcher: {len(papers)} unique PubMed abstracts")
        claims = self.writer.write(question, papers)
        log(f"Writer: {len(claims)} cited claims drafted")
        if not claims and getattr(self.writer, "last_raw", ""):
            log("Writer raw output (no parseable citations): " + self.writer.last_raw[:500])
        result = self.verifier.run(claims, papers)
        counts = {s: sum(c.status == s for c in result.claims) for s in ("kept", "recited", "dropped", "contradicted")}
        log(f"Verifier: {counts}")
        abstained = len(result.kept) < self.s.min_supported_claims
        if abstained:
            log("Abstained: not enough verified evidence")
        return Report(
            question, queries, papers, result.claims, abstained,
            getattr(self.llm, "name", "extractive (no LLM)"), self.s.nli_model,
            time.time() - t0, trace,
        )
