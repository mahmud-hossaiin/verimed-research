"""Evaluate the Verifier agent on SciFact (Wadden et al., EMNLP 2020).

Task: given a scientific claim and a cited abstract, predict SUPPORTED,
CONTRADICTED or NOT_ENOUGH_INFO. SciFact's expert labels are the gold standard.

Protocol (no test-set peeking):
  1. Score every (claim, cited abstract) pair in the train and dev splits.
  2. Tune the two decision thresholds on TRAIN (grid search, macro-F1).
  3. Report on DEV (SciFact's test labels are hidden).

Compared systems, all using the same NLI model and threshold tuning:
  - majority class
  - whole-abstract NLI (premise = the entire abstract)
  - VeriMed verifier (sentence + sentence-pair windows, max over windows)

Also reports "rationale hit rate": for correctly supported claims, how often
the evidence sentence the verifier shows the user is one of the sentences
SciFact's annotators marked as evidence. This measures whether the
explanation is faithful, not just the label.

Usage:
  python eval/scifact_verifier.py --data path/to/scifact/data
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from verimed.verifier import CONTRADICTED, NEI, SUPPORTED, HFNLIScorer, decide, window_scores  # noqa: E402

LABELS = [SUPPORTED, CONTRADICTED, NEI]
GOLD_MAP = {"SUPPORT": SUPPORTED, "CONTRADICT": CONTRADICTED}


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def build_pairs(claims, corpus):
    pairs = []
    for c in claims:
        for doc_id in c["cited_doc_ids"]:
            doc = corpus.get(doc_id)
            if doc is None:
                continue
            ev = c["evidence"].get(str(doc_id), [])
            gold = GOLD_MAP[ev[0]["label"]] if ev else NEI
            gold_sents = sorted({s for e in ev for s in e["sentences"]})
            pairs.append({"claim_id": c["id"], "claim": c["claim"], "doc_id": doc_id,
                          "title": doc["title"], "sentences": doc["abstract"],
                          "gold": gold, "gold_sents": gold_sents})
    return pairs


def score_pairs(pairs, scorer, cache_path):
    if os.path.exists(cache_path):
        cached = json.load(open(cache_path))
        if len(cached) == len(pairs):
            return cached
    out = []
    t0 = time.time()
    for k, p in enumerate(pairs):
        ws = window_scores(scorer, p["claim"], p["sentences"], p["title"])
        full = scorer([p["title"] + ". " + " ".join(p["sentences"])], p["claim"])[0]
        out.append({"windows": [[i, pe, pc] for i, _, pe, pc in ws], "full": list(full)})
        if (k + 1) % 50 == 0:
            print(f"  scored {k+1}/{len(pairs)} pairs ({time.time()-t0:.0f}s)", flush=True)
    json.dump(out, open(cache_path, "w"))
    return out


def predict(score, mode, ts, tc):
    """score: cached NLI output for one (claim, abstract) pair."""
    if mode == "full":
        rows = [(0, "", *score["full"])]
    else:
        rows = [(i, "", pe, pc) for i, pe, pc in score["windows"]]
    return decide(rows, ts, tc)


def metrics(golds, preds):
    res = {"accuracy": sum(g == p for g, p in zip(golds, preds)) / len(golds)}
    f1s = []
    for lab in LABELS:
        tp = sum(g == lab and p == lab for g, p in zip(golds, preds))
        fp = sum(g != lab and p == lab for g, p in zip(golds, preds))
        fn = sum(g == lab and p != lab for g, p in zip(golds, preds))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        res[lab] = {"precision": prec, "recall": rec, "f1": f1, "n_gold": tp + fn}
        f1s.append(f1)
    res["macro_f1"] = sum(f1s) / len(f1s)
    return res


def tune(pairs, scores, mode):
    grid = [x / 20 for x in range(2, 20)]
    golds = [p["gold"] for p in pairs]
    best = None
    for ts, tc in itertools.product(grid, grid):
        preds = [predict(s, mode, ts, tc).label for s in scores]
        f = metrics(golds, preds)["macro_f1"]
        if best is None or f > best[0]:
            best = (f, ts, tc)
    return best[1], best[2]


def rationale_hit_rate(pairs, scores, ts, tc):
    hits = n = 0
    for p, s in zip(pairs, scores):
        v = predict(s, "windows", ts, tc)
        if p["gold"] == SUPPORTED and v.label == SUPPORTED:
            n += 1
            # window starting at rationale_index covers 1 or 2 sentences
            if v.rationale_index in p["gold_sents"] or (v.rationale_index + 1) in p["gold_sents"]:
                hits += 1
    return hits / n if n else 0.0, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="SciFact data/ folder")
    ap.add_argument("--model", default="MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tag = a.model.split("/")[-1]

    corpus = {d["doc_id"]: d for d in load_jsonl(os.path.join(a.data, "corpus.jsonl"))}
    train = build_pairs(load_jsonl(os.path.join(a.data, "claims_train.jsonl")), corpus)
    dev = build_pairs(load_jsonl(os.path.join(a.data, "claims_dev.jsonl")), corpus)
    print(f"train pairs: {len(train)}, dev pairs: {len(dev)}")

    scorer = HFNLIScorer(a.model)
    tr_s = score_pairs(train, scorer, os.path.join(a.out, f"cache_train_{tag}.json"))
    dv_s = score_pairs(dev, scorer, os.path.join(a.out, f"cache_dev_{tag}.json"))

    dev_gold = [p["gold"] for p in dev]
    train_gold = [p["gold"] for p in train]
    majority = max(LABELS, key=train_gold.count)
    results = {"model": a.model, "n_train_pairs": len(train), "n_dev_pairs": len(dev),
               "dev_label_counts": {l: dev_gold.count(l) for l in LABELS}, "systems": {}}
    results["systems"]["majority_class"] = metrics(dev_gold, [majority] * len(dev))
    for mode, name in [("full", "whole_abstract_nli"), ("windows", "verimed_verifier")]:
        ts, tc = tune(train, tr_s, mode)
        preds = [predict(s, mode, ts, tc).label for s in dv_s]
        m = metrics(dev_gold, preds)
        m["thresholds"] = {"support": ts, "contradict": tc}
        if mode == "windows":
            m["rationale_hit_rate"], m["rationale_n"] = rationale_hit_rate(dev, dv_s, ts, tc)
        results["systems"][name] = m

    path = os.path.join(a.out, f"scifact_dev_{tag}.json")
    json.dump(results, open(path, "w"), indent=2)
    print(json.dumps({k: {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk in ("accuracy", "macro_f1", "rationale_hit_rate", "thresholds")}
                      for k, v in results["systems"].items()}, indent=2))
    print("saved", path)


if __name__ == "__main__":
    main()
