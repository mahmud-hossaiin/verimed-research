# VeriMed-Research

**A multi-agent deep research agent for biomedical literature that checks every claim it writes against the paper it cites, and removes the claims its sources don't support.**

[![tests](https://github.com/mahmud-hossaiin/verimed-research/actions/workflows/tests.yml/badge.svg)](https://github.com/mahmud-hossaiin/verimed-research/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue) ![license](https://img.shields.io/badge/license-MIT-green)

LLM research assistants write fluent answers with citations, but the cited paper often does not say what the sentence claims. In medicine that is a safety problem. VeriMed-Research treats every generated sentence as a hypothesis, tests it against the cited abstract with a natural language inference (NLI) model, and shows the exact evidence sentence behind each decision. When nothing survives verification, the agent **abstains** instead of guessing.

## How it works

```mermaid
flowchart LR
    Q[Question] --> P[Planner agent<br/>LLM: search queries]
    P --> S[Searcher agent<br/>Europe PMC / PubMed]
    S --> W[Writer agent<br/>LLM: one claim per sentence + PMID]
    W --> V[Verifier agent<br/>NLI over sentence windows]
    V -->|supported| K[Keep]
    V -->|wrong source| R[Re-cite to a source<br/>that supports it]
    V -->|unsupported / contradicted| D[Remove and flag]
    K & R --> A{Enough verified<br/>claims?}
    A -->|yes| OUT[Report + evidence trail]
    A -->|no| AB[Abstain]
```

| Agent | What it does | Model |
|---|---|---|
| Planner | Breaks the question into 2 to 3 PubMed keyword queries | Swappable LLM |
| Searcher | Retrieves abstracts from Europe PMC (free, no key), de-duplicates by PMID, backs off when a query is too narrow | none |
| Writer | Drafts short single-claim sentences, each with one `[PMID:…]` citation. Falls back to per-source summaries when a small model ignores the format | Swappable LLM |
| Verifier | Scores the claim against every sentence and adjacent sentence pair of the cited abstract, keeps the strongest window as the rationale, then keeps, re-cites, or removes the claim | `DeBERTa-v3-base-mnli-fever-anli` (local, free) |

The LLM is a single setting: `hf-local` (default, free, runs `Qwen2.5-1.5B-Instruct` on your machine), `anthropic`, `openai`, `gemini`, or `extractive` (no LLM at all). The Verifier is always the same local NLI model, so verification quality does not depend on a paid API.

## Results: how good is the Verifier?

Evaluated on **SciFact** (Wadden et al., EMNLP 2020): 1,409 expert-written scientific claims paired with PubMed abstracts and labelled SUPPORTS, REFUTES or NOT ENOUGH INFO. Thresholds were tuned on the train split (919 claim–abstract pairs) and results are reported on the dev split (340 pairs). SciFact's test labels are hidden, so dev is the held-out set here.

| System (same NLI model, same tuning) | Accuracy | Macro-F1 | Precision of "supported" |
|---|---|---|---|
| Majority class | 0.406 | 0.192 | 0.406 |
| Whole-abstract NLI | 0.665 | 0.654 | 0.715 |
| **VeriMed Verifier (sentence windows)** | **0.691** | **0.686** | **0.844** |

- **Precision of "supported" is the trust number.** When the Verifier keeps a claim, it is right 84% of the time, compared with 72% when the whole abstract is fed to the same model.
- **Faithful explanations.** For correctly supported claims, the evidence sentence shown to the user is one that SciFact's annotators marked as evidence in **79%** of cases (81 claims). The explanation points at the real reason, not just a plausible one.
- Per-class results are in [`results/scifact_dev_DeBERTa-v3-base-mnli-fever-anli.json`](results/scifact_dev_DeBERTa-v3-base-mnli-fever-anli.json).

These are verification scores on gold claim–abstract pairs, not end-to-end SciFact leaderboard numbers, which also include abstract retrieval.

## Example

`python -m verimed "Does metformin reduce the risk of cancer in patients with type 2 diabetes?"` with the free 1.5B local model ([full report](examples/metformin_cancer.md)):

- The Writer drafted **6** cited claims from 10 PubMed abstracts.
- The Verifier kept **1**, removed **4** that their cited abstracts do not support, and flagged **1** as contradicted by its source. For example, the claim *"Metformin reduces the risk of lung cancer compared to GLP-1RAs"* cited a study that is about GLP-1 receptor agonists, not metformin.

A small model makes many citation errors. The point of the system is that those errors are caught and shown, instead of reaching the reader.

## Quick start

```bash
git clone https://github.com/mahmud-hossaiin/verimed-research && cd verimed-research
pip install -r requirements.txt

# free, local (downloads Qwen2.5-1.5B-Instruct and the NLI model on first run)
python -m verimed "Does vitamin D supplementation prevent fractures in older adults?" --out report.md

# no LLM at all: quotes each abstract's main finding, then verifies it
python -m verimed "..." --provider extractive

# stronger LLM via an API key
pip install anthropic && export ANTHROPIC_API_KEY=...   # or: ant auth login
python -m verimed "..." --provider anthropic            # default model: claude-opus-5-5
python -m verimed "..." --provider openai --model gpt-5-mini
python -m verimed "..." --provider gemini --model gemini-2.5-flash
```

## Reproduce the evaluation

```bash
bash scripts/get_scifact.sh
python eval/scifact_verifier.py --data data/scifact/data
```

The NLI scores for every pair are cached in `results/cache_*.json`, so threshold tuning reruns in seconds. Scoring from scratch takes about 40 minutes on a 4-core CPU.

Unit tests run offline with a fake NLI model and a fake search client: `pytest -q tests`.

## Design choices

- **Claim-level verification, not answer-level.** Each sentence carries one claim and one citation, so each can be checked and removed on its own.
- **Sentence windows instead of the whole abstract.** NLI models are trained on short premises. Scoring single sentences and adjacent pairs and taking the strongest window improves precision and gives a human-readable rationale.
- **Stricter bar for re-citing.** Checking a claim against every other retrieved paper is a multiple-comparison problem, so moving a citation to a different paper needs P(support) ≥ 0.7, above the normal 0.45.
- **Abstention.** If no claim survives, the agent says the evidence is insufficient.

## Limitations

- Verification uses abstracts only, not full text, figures or tables.
- The NLI model was trained on general-domain data. A biomedical NLI model or fine-tuning on SciFact train should improve it.
- "Supported by the cited abstract" is not the same as "true": the system checks faithfulness to sources, not study quality.
- Not a medical device and not medical advice.

## Roadmap

- [ ] Multimodal evidence: verify claims against figures and tables with a vision-language model
- [ ] Biomedical NLI and fine-tuning on SciFact train; calibration of P(support)
- [ ] Study-quality signals (study design, sample size) in the evidence trail
- [ ] End-to-end evaluation on question sets such as PubMedQA
- [ ] Hugging Face Space demo

## References

- Wadden et al. *Fact or Fiction: Verifying Scientific Claims.* EMNLP 2020 (SciFact).
- Laurer et al. *Less Annotating, More Classifying: Addressing the Data Scarcity Issue of Supervised Machine Learning with Deep Transfer Learning and BERT-NLI.* Political Analysis, 2024 (the DeBERTa NLI model).
- Europe PMC RESTful Web Service: https://europepmc.org/RestfulWebService

## Author

Mahmud Hossain · MSc Data Science, Middlesex University London · [GitHub](https://github.com/mahmud-hossaiin) · [Hugging Face](https://huggingface.co/mahmud-hossaiin)

MIT License. SciFact is CC BY-NC 2.0 and is downloaded by the script, not redistributed here.
