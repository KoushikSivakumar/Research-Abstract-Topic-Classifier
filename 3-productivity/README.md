# Productivity samples

These examples use the synthetic project dataset and are not claims about real research.

## Summary

The demo contains 72 fictional records spanning 2018–2025 and eight venues. Its ten topic areas support exploration of classification and trend features. These figures were verified directly from `data/paper_abstracts.csv` with Pandas. They describe a generated example corpus only.

## Email draft

**Subject:** Review of the research abstract classifier demo

Hello,

I have prepared a Streamlit demonstration that imports research abstracts, checks required CSV fields, suggests topic tags and plain-language summaries, and drafts survey paragraphs with uploaded-paper ID checks. The bundled records are synthetic. Could you review the workflow and let me know which real, public dataset would be suitable for a supervised demonstration?

Regards,  
[Your name]

**Verification:** The email describes implemented controls; the student should review tone, recipient, and project status before sending. It has not been sent.

## Slide outline

1. **Problem:** Literature surveys involve repeated reading and manual organization.
2. **Solution:** Upload, validate, classify, summarize, explore, and draft a citation-checked paragraph.
3. **Workflow:** CSV → Pandas validation and analytics → Groq AI outputs → Python validation → student review.
4. **Evidence:** Synthetic demo dataset; mocked automated tests; live model accuracy still needs an authorized Groq run.
5. **Risks and next steps:** Verify every claim in source papers; use permitted data; run the human judgment comparison.

**Verification:** Workflow and sample-row counts were checked against source code and CSV. Claims about deployed operation are excluded because no deployment has occurred.
