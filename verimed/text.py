"""Small text helpers (no heavy NLP dependency)."""
from __future__ import annotations

import re

_ABBREV = re.compile(r"\b(e\.g|i\.e|et al|vs|Fig|approx|ca|no)\.$", re.IGNORECASE)


def split_sentences(text: str) -> list[str]:
    """Split an abstract into sentences. Keeps abbreviations like 'e.g.' intact."""
    text = re.sub(r"\s+", " ", (text or "").strip())
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])", text)
    out: list[str] = []
    for p in parts:
        if out and _ABBREV.search(out[-1]):
            out[-1] = out[-1] + " " + p
        else:
            out.append(p)
    return [s.strip() for s in out if len(s.strip()) > 3]


_HTML = re.compile(r"<[^>]+>")


def strip_html(text: str) -> str:
    return _HTML.sub("", text or "")
