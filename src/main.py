import os, re, json, hashlib
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests
import fitz
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
SUB = ROOT / "input/submission"
CORPUS = ROOT / "input/corpus"
DOWNLOADS = ROOT / "downloaded_papers"
OUT = ROOT / "output"
for d in (SUB, CORPUS, DOWNLOADS, OUT):
    d.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "ResearchIntegrityChecker/1.0"}
STOP = set("a an the and or but if of on in to for from by with at as is are was were be been this that it we our they their".split())


def extract(path):
    ext = path.suffix.lower()
    if ext == ".pdf":
        return "\n".join(page.get_text() for page in fitz.open(path))
    if ext == ".docx":
        doc = Document(path)
        return "\n".join([p.text for p in doc.paragraphs] + [" ".join(c.text for c in row.cells) for t in doc.tables for row in t.rows])
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="replace")
    return ""


def shingles(text, n=8):
    words = re.sub(r"[^a-z0-9]+", " ", text.lower()).split()
    words = [w for w in words if w not in STOP]
    return {tuple(words[i:i+n]) for i in range(max(0, len(words)-n+1))}


def discover(topic, limit):
    if not topic:
        return []
    try:
        r = requests.get("https://api.openalex.org/works",
            params={"search": topic, "filter": "is_oa:true", "per-page": limit,
                    "select": "id,doi,title,publication_year,open_access"},
            headers=HEADERS, timeout=25)
        r.raise_for_status()
        works = r.json().get("results", [])
    except Exception as e:
        return [{"error": str(e)}]
    result = []
    for w in works:
        oa = w.get("open_access") or {}
        url = oa.get("oa_url")
        item = {"title": w.get("title"), "doi": w.get("doi"),
                "year": w.get("publication_year"), "open_access_url": url}
        if url:
            try:
                host = urlparse(url).netloc
                if host:
                    response = requests.get(url, headers=HEADERS, timeout=25, stream=True)
                    response.raise_for_status()
                    ctype = response.headers.get("Content-Type", "").lower()
                    if "pdf" in ctype or response.url.lower().endswith(".pdf"):
                        name = hashlib.sha256((w.get("doi") or w.get("id")).encode()).hexdigest()[:16] + ".pdf"
                        target = DOWNLOADS / name
                        size = 0
                        with target.open("wb") as f:
                            for chunk in response.iter_content(65536):
                                if chunk:
                                    size += len(chunk)
                                    if size > 30 * 1024 * 1024:
                                        break
                                    f.write(chunk)
                        if size > 30 * 1024 * 1024:
                            target.unlink(missing_ok=True)
                            item["download"] = "skipped: over 30 MB"
                        else:
                            try:
                                fitz.open(target).close()
                                item["downloaded_file"] = name
                            except Exception:
                                target.unlink(missing_ok=True)
                                item["download"] = "OA URL did not return a readable PDF"
                    response.close()
            except Exception as e:
                item["download"] = f"unavailable: {e}"
        result.append(item)
    return result


def doi_checks(text):
    dois = sorted(set(x.rstrip(".,;)]}") for x in re.findall(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+", text, re.I)))
    out = []
    for doi in dois[:75]:
        try:
            r = requests.get("https://api.crossref.org/works/" + doi, headers=HEADERS, timeout=15)
            if r.ok:
                m = r.json().get("message", {})
                out.append({"doi": doi, "found": True, "title": (m.get("title") or [""])[0]})
            else:
                out.append({"doi": doi, "found": False, "http_status": r.status_code})
        except Exception as e:
            out.append({"doi": doi, "found": False, "error": str(e)})
    return out


def main():
    input_files = sorted(p for p in SUB.rglob("*") if p.suffix.lower() in (".pdf", ".docx", ".txt", ".md"))
    if not input_files:
        raise SystemExit("Add a PDF, DOCX or TXT file to input/submission/ before running.")
    submitted = [(p.name, extract(p)) for p in input_files]
    submitted = [(n, t) for n, t in submitted if t.strip()]
    if not submitted:
        raise SystemExit("Could not extract text from submission.")
    text = "\n".join(t for _, t in submitted)

    topic = os.getenv("RESEARCH_TOPIC", "").strip()
    try:
        limit = max(1, min(25, int(os.getenv("MAX_PAPERS", "10"))))
    except ValueError:
        limit = 10
    discovery = discover(topic, limit)

    corpus_files = sorted(p for base in (CORPUS, DOWNLOADS) for p in base.rglob("*") if p.suffix.lower() == ".pdf")
    source_shingles = {}
    for p in corpus_files:
        try:
            source_shingles[p.name] = shingles(extract(p))
        except Exception as e:
            print(f"Skipping {p}: {e}")
    target = shingles(text)
    matches = []
    for name, grams in source_shingles.items():
        shared = target & grams
        if shared:
            matches.append({"source": name, "shared_shingles": len(shared),
                            "submission_shingles_matched_percent": round(100 * len(shared) / max(1, len(target)), 2),
                            "examples": [" ".join(g) for g in list(sorted(shared))[:5]]})
    matches.sort(key=lambda x: x["submission_shingles_matched_percent"], reverse=True)

    words = re.findall(r"\b[a-zA-Z']+\b", text)
    sentences = [s for s in re.split(r"[.!?]+", text) if len(s.split()) >= 5]
    ai_features = {
        "status": "insufficient_text" if len(words) < 100 else "heuristic_features_only",
        "word_count": len(words),
        "sentence_count": len(sentences),
        "average_sentence_length": round(sum(len(s.split()) for s in sentences) / max(1, len(sentences)), 2),
        "type_token_ratio": round(len(set(w.lower() for w in words)) / max(1, len(words)), 3),
        "note": "Not an AI detector and not evidence of AI authorship. These features have no validated probability."
    }

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "submitted_files": [{"name": n, "word_count": len(t.split())} for n, t in submitted],
        "comparison_corpus_count": len(source_shingles),
        "similarity_matches": matches,
        "doi_checks": doi_checks(text),
        "ai_text_features": ai_features,
        "openalex_discovery": discovery,
        "limitations": [
            "Similarity checks only compare against documents in the supplied or retrieved corpus.",
            "The shingle overlap percentage is not a Turnitin/iThenticate score.",
            "AI authorship cannot be reliably inferred from generic text statistics.",
            "A valid DOI confirms registry metadata, not that the source supports the associated claim."
        ]
    }
    (OUT / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    rows = "".join(f"<tr><td>{x['source']}</td><td>{x['shared_shingles']}</td><td>{x['submission_shingles_matched_percent']}%</td></tr>" for x in matches)
    if not rows:
        rows = "<tr><td colspan='3'>No matches in available corpus.</td></tr>"
    doirows = "".join(f"<tr><td>{x['doi']}</td><td>{'Found' if x.get('found') else 'Not found'}</td><td>{x.get('title', x.get('http_status', x.get('error','')))}</td></tr>" for x in report["doi_checks"])
    if not doirows:
        doirows = "<tr><td colspan='3'>No DOI strings found.</td></tr>"
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Research Integrity Report</title>
<style>body{{font:15px system-ui;max-width:1000px;margin:32px auto;padding:0 16px;color:#18202a}}table{{border-collapse:collapse;width:100%;margin:12px 0 24px}}td,th{{border:1px solid #ccc;padding:8px;text-align:left;overflow-wrap:anywhere}}th{{background:#eee}}.warn{{background:#fff3cd;padding:12px}}</style></head><body>
<h1>Research Integrity Report</h1><p>Generated {report['generated_at']}</p>
<p class="warn"><b>Screening aid only.</b> This report is not a misconduct verdict. Similarity depends on the available corpus. AI-writing features cannot establish authorship.</p>
<h2>Submitted files</h2><ul>{''.join(f'<li>{n}: {len(t.split())} words</li>' for n,t in submitted)}</ul>
<h2>Text overlap</h2><p>Shared 8-word shingles as a percentage of submission shingles.</p><table><tr><th>Source</th><th>Shared</th><th>Matched</th></tr>{rows}</table>
<h2>DOI checks</h2><table><tr><th>DOI</th><th>Crossref</th><th>Metadata</th></tr>{doirows}</table>
<h2>Text features (not AI verdict)</h2><pre>{json.dumps(ai_features, indent=2)}</pre>
<h2>Paper discovery</h2><p>{len(discovery)} OpenAlex records returned for: {topic or '(no topic supplied)'}</p>
<h2>Limitations</h2><ul>{''.join(f'<li>{x}</li>' for x in report['limitations'])}</ul>
</body></html>"""
    (OUT / "report.html").write_text(html, encoding="utf-8")
    print(f"Done: {len(matches)} matching corpus source(s), {len(corpus_files)} reference PDF(s).")

if __name__ == "__main__":
    main()
