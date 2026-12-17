# Individual AI mini-project evidence

This folder points to the runnable project in the repository root. The problem statement, prompt workflow, implementation, sample data, test cases, prompt experiment, and responsible-AI checks are documented in the root [README](../README.md), [prompts](../prompts/), and [test log](../test-log.md).

## Demonstration workflow

1. Run `streamlit run app.py` from the repository root.
2. Load the labeled synthetic dataset or upload a permitted CSV.
3. Inspect year and venue counts before using AI.
4. Configure a private Groq key, edit the taxonomy, and classify a batch.
5. Inspect summaries and tags in Research Explorer.
6. Generate a survey for tags with at least two matching papers and inspect the validated source-ID table.

The sample dataset is fictional. Live AI use needs a user-supplied Groq key; all offline automated tests use mocks.
