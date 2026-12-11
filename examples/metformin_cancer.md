# Does metformin reduce the risk of cancer in patients with type 2 diabetes?

## Verified answer

- Metformin reduces the risk of cancer recurrence and mortality compared to other antidiabetic medications in patients with type 2 diabetes. [PMID:43123373]

## Evidence trail

| # | Claim | Cited | Verdict | P(support) | Evidence sentence |
|---|---|---|---|---|---|
| 1 | Metformin reduces the risk of cancer recurrence and mortality compared to other antidiabetic medications in patients with type 2 diabetes. | 43123373 | ✅ supported | 0.80 | Null associations were observed for use of sulfonylureas/thiazolidinediones versus other studied medications. Our findings showed decreased risk of recurrence and mortality in patients treated with metformin, but not oth… |
| 2 | Metformin has potential anticancer effects by modulating interconnected metabolic and signaling pathways in diabetes mellitus-associated cancers. | 42939624 | ❌ unsupported, removed | 0.31 | Metformin, an antidiabetic drug, demonstrated potential anticancer effects via modulation of these interconnected pathways. Overall, this review underscores a biologically intertwined relationship between diabetes mellit… |
| 3 | Metformin reduces the risk of cancer in patients with type 2 diabetes. | 42991559 | ❌ unsupported, removed | 0.12 | Nonetheless, prominent challenges remain: conflicting clinical data on the anti-PDAC potential of metformin and GLP-1RAs, ethnic heterogeneity limiting the generalizability of current prediction models, and up to 88% T3c… |
| 4 | Metformin reduces the risk of death, liver transplantation, hepatic decompensation, and hepatocellular carcinoma in patients with type 2 diabetes and cirrhosis. | 43107144 | ❌ unsupported, removed | 0.02 | GLP-1RAs and SGLT2 inhibitors were associated with a lower risk of hepatic decompensation (HR 0.69, 95% CI 0.55-0.86, low certainty; HR 0.67, 95% CI 0.58-0.76, low certainty, respectively). SGLT2 inhibitors were the only… |
| 5 | Metformin reduces the risk of lung cancer compared to GLP-1RAs in patients with type 2 diabetes. | 43024059 | ⚠️ contradicted by source, removed | 0.19 | Glucagon-like peptide-1 receptor agonists and lung cancer risk in patients with type 2 diabetes and pulmonary nodules. BackgroundGlucagon-like peptide-1 receptor agonists (GLP-1RAs) are associated with lower risk of seve… |
| 6 | Metformin does not reduce the risk of cancer in patients with type 2 diabetes. | 43141811 | ❌ unsupported, removed | 0.01 | GLP-1 receptor agonists in cardiometabolic disease: a meta-analysis of 102,486 patients. Glucagon-like peptide-1 receptor agonists (GLP-1 RAs) may provide cardiovascular benefits beyond glycaemic control. |

## Sources

- [PMID:43123373](https://pubmed.ncbi.nlm.nih.gov/43123373/) Antidiabetic medications and risk of breast cancer recurrence and mortality. *Cancer causes & control : CCC* (2026)
- [PMID:42939624](https://pubmed.ncbi.nlm.nih.gov/42939624/) Diabetes and Cancer-Pathophysiology and Clinical Implications: A Systematic Review. *Current issues in molecular biology* (2026)
- [PMID:42991559](https://pubmed.ncbi.nlm.nih.gov/42991559/) Bidirectional relationship between diabetes and pancreatic cancer: from mechanistic investigation to clinical application. *Frontiers in endocrinology* (2026)
- [PMID:43107144](https://pubmed.ncbi.nlm.nih.gov/43107144/) Antidiabetic medications and liver-related outcomes in patients with type 2 diabetes and cirrhosis: A GRADE-Assessed systematic review and meta-analysis. *Therapeutic advances in endocrinology and metabolism* (2026)
- [PMID:42939546](https://pubmed.ncbi.nlm.nih.gov/42939546/) Metformin, SGLT2 Inhibitors, and Intermittent Fasting: Convergent Pathways to Healthspan Extension, Cardiovascular Longevity, and Cancer Prevention-A Narrative Review. *Current issues in molecular biology* (2026)
- [PMID:43024059](https://pubmed.ncbi.nlm.nih.gov/43024059/) Glucagon-like peptide-1 receptor agonists and lung cancer risk in patients with type 2 diabetes and pulmonary nodules. *Cancer epidemiology, biomarkers & prevention : a publication of the American Association for Cancer Research, cosponsored by the American Society of Preventive Oncology* (2026)
- [PMID:43121617](https://pubmed.ncbi.nlm.nih.gov/43121617/) Metformin in Type 2 Diabetes During COVID-19: Glycaemic Control, Potential Renal Effect and Evidence of the Omicron XBB Era-A Narrative Review. *Health science reports* (2026)
- [PMID:43141811](https://pubmed.ncbi.nlm.nih.gov/43141811/) GLP-1 receptor agonists in cardiometabolic disease: a meta-analysis of 102,486 patients. *Archives of medical sciences. Atherosclerotic diseases* (2026)
- [PMID:42530338](https://pubmed.ncbi.nlm.nih.gov/42530338/) Effect of Medications for Type 2 Diabetes on Cardiovascular Events and Mortality: A Comprehensive Pairwise and Network Meta-Analysis. *Diabetes, obesity & metabolism* (2026)
- [PMID:42864845](https://pubmed.ncbi.nlm.nih.gov/42864845/) Gene-Guided Therapy in Type 2 Diabetes Mellitus: An Integrative Review of the Pharmacogenetics of Metformin and Sodium-Glucose Cotransporter-2 Inhibitors. *Endocrinology, diabetes & metabolism* (2026)

## Run details

- Planner/Writer LLM: `hf-local:Qwen/Qwen2.5-1.5B-Instruct`
- Verifier NLI model: `MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli`
- Search queries: `metformin reduce risk cancer type diabetes`, `metformin AND type 2 diabetes AND cancer prevention`, `metformin AND type 2 diabetes AND mortality reduction`
- Time: 174.2s

```
Planner: 3 queries: ['metformin reduce risk cancer type diabetes', 'metformin AND type 2 diabetes AND cancer prevention', 'metformin AND type 2 diabetes AND mortality reduction']
Searcher: 10 unique PubMed abstracts
Writer: 6 cited claims drafted
Verifier: {'kept': 1, 'recited': 0, 'dropped': 4, 'contradicted': 1}
```
