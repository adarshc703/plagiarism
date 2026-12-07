# Upload worker setup

The GitHub Pages site is static. This Cloudflare Worker is the small authenticated service that writes the uploaded PDF to the repository.

## Important privacy warning

The repository is public. This worker writes the PDF to `input/submission/submission.pdf`, so the uploaded PDF becomes publicly accessible in the repository history. Only use this demo with papers that are safe to publish. Do not upload unpublished, confidential, personal, or restricted papers.

## 1. Create a GitHub fine-grained token

Create a fine-grained personal access token limited to this repository:
- Repository access: only `adarshc703/plagiarism`
- Repository permissions: **Contents: Read and write**
- No other permissions

## 2. Deploy the Worker

Install Wrangler and log in:

```bash
npm install -g wrangler
wrangler login
cd worker
wrangler deploy
```

Copy the deployed `https://....workers.dev` URL.

## 3. Add Worker secrets

From the `worker` directory:

```bash
wrangler secret put GITHUB_TOKEN
wrangler secret put UPLOAD_KEY
```

Enter the fine-grained token for `GITHUB_TOKEN`. Set a strong, unique passcode for `UPLOAD_KEY`; share that passcode only with people allowed to submit.

## 4. Connect the Pages form

In the root `index.html`, replace:

```js
const WORKER_URL = "https://REPLACE-WITH-YOUR-WORKER.workers.dev";
```

with the deployed Worker URL, then commit the updated `index.html`.

## 5. Enable GitHub Pages

In the repository: **Settings → Pages → Deploy from a branch → main → /(root) → Save**.

The site URL will be:

`https://adarshc703.github.io/plagiarism/`

## 6. Run the checker

After a successful upload, open **Actions → Research Integrity Check → Run workflow**. Download the `research-integrity-report` artifact after it finishes.

The upload replaces the previous `input/submission/submission.pdf`. It does not start GitHub Actions automatically.
