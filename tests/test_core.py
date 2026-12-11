"""Offline unit tests: fake NLI scorer and fake search, no downloads."""
from verimed.agents import Claim, Planner, VerifierAgent, Writer, keywords, parse_claims
from verimed.config import Settings
from verimed.pipeline import DeepResearchAgent
from verimed.report import to_markdown
from verimed.search import Paper
from verimed.text import split_sentences
from verimed.verifier import CONTRADICTED, NEI, SUPPORTED, Verifier, decide


def fake_scorer(premises, hypothesis):
    """Entails if all hypothesis words appear in the premise; contradicts on 'not'."""
    out = []
    h = set(hypothesis.lower().strip(".").split())
    for p in premises:
        words = set(p.lower().replace(".", "").split())
        if h <= words:
            out.append((0.95, 0.01))
        elif "not" in words and (h - {"not"}) <= words:
            out.append((0.02, 0.9))
        else:
            out.append((0.1, 0.1))
    return out


PAPERS = [
    Paper("1", "Aspirin trial", "Background here. Aspirin reduces stroke risk. Conclusions: aspirin reduces stroke risk"),
    Paper("2", "Statin study", "Methods here. Statins lower cholesterol in adults."),
]


def test_split_sentences_keeps_abbreviations():
    s = split_sentences("We used drugs, e.g. aspirin. Results were good. Fig. 2 shows it.")
    assert s[0].startswith("We used drugs, e.g. aspirin")
    assert len(s) == 3


def test_parse_claims():
    cs = parse_claims("- Aspirin reduces stroke risk [PMID:12345678]\n- No citation here\n2. Statins lower cholesterol (PMID: 23456789, 34567890)")
    assert [c.pmid for c in cs] == ["12345678", "23456789"]
    assert cs[0].text == "Aspirin reduces stroke risk."


def test_decide_labels():
    assert decide([(0, "x", 0.9, 0.05)]).label == SUPPORTED
    assert decide([(0, "x", 0.1, 0.8)]).label == CONTRADICTED
    assert decide([(0, "x", 0.3, 0.3)]).label == NEI
    assert decide([]).label == NEI


def test_verifier_agent_keeps_recites_and_drops():
    agent = VerifierAgent(Verifier(fake_scorer))
    claims = [
        Claim("aspirin reduces stroke risk", "1"),
        Claim("statins lower cholesterol", "1"),  # wrong citation, should be re-cited to 2
        Claim("aspirin cures cancer", "1"),  # unsupported anywhere
    ]
    res = agent.run(claims, PAPERS)
    assert [c.status for c in res.claims] == ["kept", "recited", "dropped"]
    assert res.claims[1].final_pmid == "2"


class FakeSearch:
    def search(self, q, n=5):
        return PAPERS


def test_pipeline_extractive_end_to_end():
    s = Settings(llm_provider="extractive")
    agent = DeepResearchAgent(s, scorer=fake_scorer, search_client=FakeSearch())
    r = agent.run("Does aspirin reduce stroke risk?")
    assert not r.abstained
    assert r.kept
    md = to_markdown(r)
    assert "Evidence trail" in md and "PMID:1" in md


def test_abstains_when_nothing_verifies():
    class Empty:
        def search(self, q, n=5):
            return []
    r = DeepResearchAgent(Settings(llm_provider="extractive"), scorer=fake_scorer, search_client=Empty()).run("x?")
    assert r.abstained


def test_keywords_and_planner_fallback():
    assert keywords("Does aspirin reduce the risk of stroke?") == "aspirin reduce risk stroke"
    assert Planner(None).plan("Does aspirin reduce the risk of stroke?") == ["aspirin reduce risk stroke"]


def test_writer_extractive_picks_conclusion():
    cs = Writer(None).write("q", PAPERS)
    assert cs[0].pmid == "1" and "aspirin reduces stroke risk" in cs[0].text


class ScriptedLLM:
    name = "scripted"

    def __init__(self, replies):
        self.replies = list(replies)

    def generate(self, system, prompt, max_tokens=1024):
        return self.replies.pop(0)


def test_writer_falls_back_to_per_source_when_citations_missing():
    llm = ScriptedLLM(["A summary with no citations at all.", "Aspirin reduces stroke risk.", "IRRELEVANT"])
    cs = Writer(llm).write("q", PAPERS)
    assert [(c.text, c.pmid) for c in cs] == [("Aspirin reduces stroke risk.", "1")]
