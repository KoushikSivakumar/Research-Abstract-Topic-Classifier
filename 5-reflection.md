# Reflection (personalize before submission)

> Draft for the student to edit in their own words. Do not submit this as personal reflection until it accurately describes your experience.

This project demonstrates how an LLM can help organize abstracts, while ordinary Python should enforce data and citation rules. The useful part of AI is producing a first-pass label, readable summary, or synthesis. Its limitations are that an output can sound confident while missing nuance or overstating evidence.

I learned that prompt instructions alone are not a reliable security boundary. The application checks the JSON structure, allowed taxonomy labels, and citation IDs in Python, and it uses Pandas for all counts. I also learned to test error cases with mocked model responses so validation can be checked without spending API credits.

Before using this on real papers, I would compare model tags with my own judgment, inspect every generated summary and survey claim against the original sources, and use only material I am allowed to send to an external API. I would record actual live-model results and failures instead of assuming that a valid JSON response is accurate.

**Personal edits:** Add a concrete bug you found, a test that surprised you, what you changed, and what you would do differently next time.
