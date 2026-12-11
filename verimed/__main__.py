"""CLI: python -m verimed "Does metformin reduce cancer risk in diabetics?" """
from __future__ import annotations

import argparse
import sys

from .config import Settings
from .pipeline import DeepResearchAgent
from .report import to_markdown


def main(argv=None):
    ap = argparse.ArgumentParser(prog="verimed", description=__doc__)
    ap.add_argument("question")
    ap.add_argument("--provider", default=None,
                    help="hf-local (default, free) | anthropic | openai | gemini | extractive")
    ap.add_argument("--model", default=None, help="model name for the provider")
    ap.add_argument("--papers", type=int, default=5, help="papers per search query")
    ap.add_argument("--out", default=None, help="write the Markdown report here")
    a = ap.parse_args(argv)
    s = Settings()
    if a.provider:
        s.llm_provider = a.provider
    if a.model:
        s.llm_model = a.model
    s.papers_per_query = a.papers
    report = DeepResearchAgent(s).run(a.question)
    md = to_markdown(report)
    if a.out:
        with open(a.out, "w") as f:
            f.write(md)
    sys.stdout.write(md)


if __name__ == "__main__":
    main()
