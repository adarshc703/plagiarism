# Research Integrity Checker

GitHub Actions-based screening for research papers and literature surveys, with a public GitHub Pages submission form.

## Public upload website

After GitHub Pages and the Cloudflare Worker are configured, share:

`https://adarshc703.github.io/plagiarism/`

A friend selects a PDF and enters the upload passcode. The Worker replaces `input/submission/submission.pdf` in this repository. It does **not** start the workflow automatically.

**Public repository warning:** this repository is public, so uploaded PDFs committed here can be viewed and downloaded by anyone, and remain in Git history even after a later replacement or deletion. Only accept papers that are safe to publish. Do not use this setup for confidential, unpublished, personal, or restricted papers.

See [worker/README.md](worker/README.md) for the one-time Cloudflare Worker setup and secrets.

## Run the check manually

1. Wait for the website to confirm that the upload completed.
2. Open **Actions → Research Integrity Check → Run workflow**.
3. Optionally enter a research topic for OpenAlex discovery.
4. Download the `research-integrity-report` artifact from the completed run.

You can also add your own documents to `input/submission/` and comparison PDFs to `input/corpus/`.

## Checks

- Exact/near-exact textual overlap against supplied and downloaded corpus PDFs.
- DOI metadata lookup through Crossref.
- OpenAlex paper discovery and open-access PDF retrieval where an OA URL is supplied.
- Basic, transparent text features that may be associated with AI-written prose.

## Important limitations

This is not Turnitin or iThenticate and does not search a global academic corpus. Similarity is limited to the files actually available to the workflow. The reported percentage is shingle coverage, not a commercial similarity score.

The AI-writing section reports simple text features only. It does not produce a reliable AI probability and cannot prove authorship. False positives and false negatives are possible.

The workflow downloads only openly accessible PDF URLs exposed through OpenAlex. It does not bypass paywalls or publisher access controls.

Use only documents you have permission to process. GitHub-hosted runners process uploaded material in GitHub's environment.
