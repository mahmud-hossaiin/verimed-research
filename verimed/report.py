"""Render a Report as Markdown with a per-claim evidence trail."""
from __future__ import annotations

from .pipeline import Report

BADGE = {"kept": "✅ supported", "recited": "🔁 supported (re-cited)", "dropped": "❌ unsupported, removed",
         "contradicted": "⚠️ contradicted by source, removed"}


def to_markdown(r: Report) -> str:
    by_id = {p.pmid: p for p in r.papers}
    out = [f"# {r.question}", ""]
    if r.abstained:
        out += ["**Answer:** Not enough verified evidence was found to answer this question. "
                "The agent abstains instead of guessing.", ""]
    else:
        out.append("## Verified answer\n")
        for c in r.kept:
            out.append(f"- {c.text} [PMID:{c.final_pmid}]")
        out.append("")
    out += ["## Evidence trail", "",
            "| # | Claim | Cited | Verdict | P(support) | Evidence sentence |",
            "|---|---|---|---|---|---|"]
    for i, c in enumerate(r.claims, 1):
        v = c.verdict
        cited = c.pmid if c.status != "recited" else f"{c.pmid} → {c.final_pmid}"
        ev = (v.rationale[:220] + "…") if v and len(v.rationale) > 220 else (v.rationale if v else "")
        out.append(f"| {i} | {c.text} | {cited} | {BADGE[c.status]} | {v.p_support:.2f} | {ev.replace('|', '/')} |")
    out += ["", "## Sources", ""]
    for p in r.papers:
        out.append(f"- [PMID:{p.pmid}]({p.url}) {p.title}. *{p.journal}* ({p.year})")
    out += ["", "## Run details", "", f"- Planner/Writer LLM: `{r.llm_name}`",
            f"- Verifier NLI model: `{r.nli_model}`", f"- Search queries: {', '.join(f'`{q}`' for q in r.queries)}",
            f"- Time: {r.seconds:.1f}s", ""]
    out += ["```"] + r.trace + ["```", ""]
    return "\n".join(out)
