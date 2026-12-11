"""Verifier agent: checks a claim against the sentences of a cited abstract
with a natural language inference (NLI) model.

For every evidence window (single sentences and adjacent pairs) the NLI model
gives P(entailment), P(neutral), P(contradiction) with the window as premise
and the claim as hypothesis. The claim's verdict comes from the strongest
window, and that window is returned as the human-readable rationale.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

SUPPORTED = "SUPPORTED"
CONTRADICTED = "CONTRADICTED"
NEI = "NOT_ENOUGH_INFO"


@dataclass
class Verdict:
    label: str
    p_support: float
    p_contradict: float
    rationale: str  # the evidence window that drove the decision
    rationale_index: int  # index of the first sentence in that window


class NLIScorer(Protocol):
    def __call__(self, premises: Sequence[str], hypothesis: str) -> list[tuple[float, float]]:
        """Return (p_entail, p_contradict) for each premise."""


class HFNLIScorer:
    """Any Hugging Face sequence-classification NLI model (MNLI-style labels)."""

    def __init__(self, model_name: str, device: str | None = None, batch_size: int = 16):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_name).eval()
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device)
        self.batch_size = batch_size
        labels = {v.lower(): int(k) for k, v in self.model.config.id2label.items()}
        self.i_ent = labels["entailment"]
        self.i_con = labels["contradiction"]

    def __call__(self, premises, hypothesis):
        out: list[tuple[float, float]] = []
        for i in range(0, len(premises), self.batch_size):
            chunk = list(premises[i : i + self.batch_size])
            enc = self.tok(
                chunk, [hypothesis] * len(chunk), truncation=True, max_length=384,
                padding=True, return_tensors="pt",
            ).to(self.device)
            with self.torch.no_grad():
                probs = self.model(**enc).logits.softmax(-1).cpu().tolist()
            out += [(p[self.i_ent], p[self.i_con]) for p in probs]
        return out


def evidence_windows(sentences: Sequence[str], max_window: int = 2) -> list[tuple[int, str]]:
    wins = []
    for w in range(1, max_window + 1):
        for i in range(0, max(len(sentences) - w + 1, 0)):
            wins.append((i, " ".join(sentences[i : i + w])))
    return wins


def window_scores(scorer: NLIScorer, claim: str, sentences: Sequence[str], title: str = ""):
    """Raw scores for every evidence window: list of (start_idx, text, p_e, p_c)."""
    wins = evidence_windows(sentences)
    if title:
        wins = [(i, f"{title}. {t}") if i == 0 else (i, t) for i, t in wins]
    if not wins:
        return []
    probs = scorer([t for _, t in wins], claim)
    return [(i, t, pe, pc) for (i, t), (pe, pc) in zip(wins, probs)]


def decide(scores, support_threshold: float = 0.5, contradict_threshold: float = 0.5) -> Verdict:
    if not scores:
        return Verdict(NEI, 0.0, 0.0, "", -1)
    best_e = max(scores, key=lambda s: s[2])
    best_c = max(scores, key=lambda s: s[3])
    pe, pc = best_e[2], best_c[3]
    if pe >= support_threshold and pe >= pc:
        return Verdict(SUPPORTED, pe, pc, best_e[1], best_e[0])
    if pc >= contradict_threshold:
        return Verdict(CONTRADICTED, pe, pc, best_c[1], best_c[0])
    return Verdict(NEI, pe, pc, best_e[1], best_e[0])


class Verifier:
    def __init__(self, scorer: NLIScorer, support_threshold=0.5, contradict_threshold=0.5):
        self.scorer = scorer
        self.ts = support_threshold
        self.tc = contradict_threshold

    def verify(self, claim: str, sentences: Sequence[str], title: str = "") -> Verdict:
        return decide(window_scores(self.scorer, claim, sentences, title), self.ts, self.tc)
