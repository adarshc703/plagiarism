# Research Integrity Checker

GitHub Actions-only screening for research papers and literature surveys.

## Run it

1. Add your document (PDF, DOCX or TXT) to `input/submission/`.
2. Add any papers you are authorized to use for comparison to `input/corpus/`.
3. Open **Actions → Research Integrity Check → Run workflow**.
4. Optionally enter a research topic for OpenAlex discovery.
5. Download the `research-integrity-report` artifact from the completed run.

## Checks

- Exact/near-exact textual overlap against supplied and downloaded corpus PDFs.
- DOI metadata lookup through Crossref.
- OpenAlex paper discovery and open-access PDF retrieval where an OA URL is supplied.
- Basic, transparent text features that may be associated with AI-written prose.

## Important limitations

This is not Turnitin or iThenticate and does not search a global academic corpus. Similarity is limited to the files actually available to the workflow. The reported percentage is shingle coverage, not a commercial similarity score.

The AI-writing section reports simple text features only. It does not produce a reliable AI probability and cannot prove authorship. False positives and false negatives are possible.

The workflow downloads only openly accessible PDF URLs exposed through OpenAlex. It does not bypass paywalls or publisher access controls.

Use only documents you have permission to process. GitHub-hosted runners process uploaded material in GitHub's environment; keep confidential or unpublished research out unless this is acceptable to you.

