const MAX_BYTES = 15 * 1024 * 1024;
const REPO = "adarshc703/plagiarism";
const TARGET_PATH = "input/submission/submission.pdf";
const ALLOWED_ORIGIN = "https://adarshc703.github.io";

function cors(origin) {
  return {
    "Access-Control-Allow-Origin": origin === ALLOWED_ORIGIN ? ALLOWED_ORIGIN : ALLOWED_ORIGIN,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-Upload-Key, X-File-Name",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin"
  };
}
function json(data, status, origin) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json", ...cors(origin) }
  });
}
async function github(env, path, options = {}) {
  return fetch("https://api.github.com/repos/" + REPO + "/contents/" + path, {
    ...options,
    headers: {
      "Accept": "application/vnd.github+json",
      "Authorization": "Bearer " + env.GITHUB_TOKEN,
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "research-integrity-upload",
      ...(options.headers || {})
    }
  });
}
function toBase64(bytes) {
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}
export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(origin) });
    if (origin !== ALLOWED_ORIGIN) return json({ error: "Origin not allowed." }, 403, origin);
    if (request.method !== "POST") return json({ error: "Use POST to upload a PDF." }, 405, origin);
    if (!env.GITHUB_TOKEN || !env.UPLOAD_KEY) return json({ error: "Upload service is not configured." }, 500, origin);
    if (request.headers.get("X-Upload-Key") !== env.UPLOAD_KEY) return json({ error: "Incorrect upload passcode." }, 401, origin);
    const type = (request.headers.get("Content-Type") || "").toLowerCase();
    if (!type.includes("application/pdf")) return json({ error: "Only PDF files are accepted." }, 415, origin);
    const length = Number(request.headers.get("Content-Length") || 0);
    if (length > MAX_BYTES) return json({ error: "PDF exceeds the 15 MB limit." }, 413, origin);
    const bytes = new Uint8Array(await request.arrayBuffer());
    if (!bytes.length || bytes.length > MAX_BYTES) return json({ error: "Empty file or PDF exceeds the 15 MB limit." }, 413, origin);
    if (String.fromCharCode(...bytes.subarray(0, 5)) !== "%PDF-") return json({ error: "The uploaded file does not have a valid PDF header." }, 400, origin);

    let sha;
    const current = await github(env, TARGET_PATH);
    if (current.ok) {
      const existing = await current.json();
      sha = existing.sha;
    } else if (current.status !== 404) {
      return json({ error: "Could not check the existing submission file." }, 502, origin);
    }
    const payload = {
      message: "Upload research paper through submission page",
      content: toBase64(bytes),
      ...(sha ? { sha } : {})
    };
    const saved = await github(env, TARGET_PATH, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!saved.ok) {
      const detail = await saved.text();
      return json({ error: "GitHub could not save the PDF. " + detail.slice(0, 220) }, 502, origin);
    }
    return json({ ok: true, message: "PDF uploaded. The repository owner can run GitHub Actions now." }, 200, origin);
  }
};