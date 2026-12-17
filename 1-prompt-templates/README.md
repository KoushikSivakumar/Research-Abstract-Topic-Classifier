# Five prompt templates: before and after

These short examples illustrate improvements students can measure. Replace placeholders with real task outputs and record observed scores before portfolio submission. The measured-result column is intentionally marked **not yet measured**; no AI run is claimed here.

| # | Use | Weak original | Improved version | Result |
|---|---|---|---|---|
| 1 | Topic tagging | “Classify this paper.” | “Choose 1–3 exact labels only from this taxonomy. Cite abstract evidence in a one-sentence rationale. Return the stated JSON schema.” | Not yet measured against a model. |
| 2 | Plain-language explanation | “Summarize this.” | “Explain the purpose, approach, and stated result for a general reader in about 40 words. Add no facts or numbers absent from the supplied text; state when evidence is insufficient.” | Not yet measured against a model. |
| 3 | Evidence-based synthesis | “Write a literature review.” | “Synthesize only these supplied records. Cite every claim using their exact IDs; use no external facts, author names, or DOI. Return insufficient evidence when fewer than two records support the topic.” | Not yet measured against a model. |
| 4 | Structured extraction | “Get the important details.” | “Extract only fields present in the source. Return JSON matching this schema; use null for absent details and do not infer values.” | Not yet measured against a model. |
| 5 | Error explanation | “Fix this CSV.” | “Inspect the provided validation message and column header row. Identify the smallest correction; do not change record values. Show the corrected header only if enough evidence exists.” | Not yet measured against a model. |

For each prompt, compare the same inputs, score correctness with a fixed rubric, and report actual failures and results. The live application prompts are the files under `../prompts/`.
