#!/usr/bin/env python3
"""Minimal Tailscale-only Document-to-Audiobook web converter for Kokoro-FastAPI.

Accepts pasted text or uploaded .txt / .md / .pdf / .epub / .docx files, extracts
clean text, synthesizes speech chunk-by-chunk via http://kokoro:8880/v1/audio/speech,
muxes valid duration/ID3 metadata with ffmpeg, and writes straight into
/audiobooks/<Author>/<Title>/<Title>.mp3 for Audiobookshelf to pick up instantly.
"""

from __future__ import annotations

import cgi
import html
import io
import json
import os
import pathlib
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KOKORO_URL = os.environ.get("KOKORO_URL", "http://kokoro:8880").rstrip("/")
AUDIOBOOKS_DIR = pathlib.Path(os.environ.get("AUDIOBOOKS_DIR", "/audiobooks"))
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
CHUNK_CHARS = 900
SAFE_RE = re.compile(r"[^A-Za-z0-9 _.-]+")

JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
JOB_QUEUE: queue.Queue[str] = queue.Queue()
VOICES_CACHE: tuple[float, list[str]] = (0.0, [])

DEFAULT_VOICES = [
    "af_heart",
    "af_bella",
    "af_nova",
    "am_adam",
    "am_michael",
    "bf_emma",
    "bm_george",
]


def safe_segment(raw: str, fallback: str) -> str:
    cleaned = SAFE_RE.sub("", (raw or "").strip()).strip(". ").replace("..", "")
    cleaned = re.sub(r"\s+", " ", cleaned)[:80]
    return cleaned or fallback


def fetch_voices() -> list[str]:
    global VOICES_CACHE
    now = time.time()
    if VOICES_CACHE[1] and (now - VOICES_CACHE[0]) < 600:
        return VOICES_CACHE[1]
    try:
        with urllib.request.urlopen(f"{KOKORO_URL}/v1/audio/voices", timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
        voices = data.get("voices") or []
        if isinstance(voices, list) and voices:
            out: list[str] = []
            for v in voices[:60]:
                if isinstance(v, dict):
                    vid = v.get("id") or v.get("name")
                    if vid:
                        out.append(str(vid))
                else:
                    out.append(str(v))
            if out:
                VOICES_CACHE = (now, out)
                return out
    except Exception:
        pass
    return VOICES_CACHE[1] or DEFAULT_VOICES


def extract_text(filename: str, payload: bytes) -> str:
    ext = pathlib.Path(filename or "").suffix.lower()
    if ext in {".txt", ".md", ""}:
        return payload.decode("utf-8", errors="replace")
    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(payload))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)
    if ext == ".docx":
        import docx

        doc = docx.Document(io.BytesIO(payload))
        return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if ext == ".epub":
        import ebooklib
        from bs4 import BeautifulSoup
        from ebooklib import epub

        with tempfile.NamedTemporaryFile(suffix=".epub") as tmp:
            tmp.write(payload)
            tmp.flush()
            book = epub.read_epub(tmp.name)
        parts: list[str] = []
        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            soup = BeautifulSoup(item.get_content(), "html.parser")
            txt = soup.get_text("\n", strip=True)
            if txt:
                parts.append(txt)
        return "\n\n".join(parts)
    raise ValueError(f"Unsupported file type: {ext or '(none)'}. Use .txt, .md, .pdf, .epub, or .docx.")


def chunk_text(text: str, max_len: int = CHUNK_CHARS) -> list[str]:
    # Collapse excess whitespace while keeping paragraph breaks
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: list[str] = []
    cur = ""
    for para in paragraphs:
        sentences = re.split(r"(?<=[.!?])\s+", para.replace("\n", " "))
        for sent in sentences:
            sent = sent.strip()
            if not sent:
                continue
            if len(sent) > max_len:
                for i in range(0, len(sent), max_len):
                    piece = sent[i : i + max_len].strip()
                    if cur:
                        chunks.append(cur)
                        cur = ""
                    if piece:
                        chunks.append(piece)
                continue
            if len(cur) + len(sent) + 1 <= max_len:
                cur = f"{cur} {sent}".strip()
            else:
                if cur:
                    chunks.append(cur)
                cur = sent
    if cur:
        chunks.append(cur)
    return chunks


def synthesize_chunk(text: str, voice: str, speed: float, out_path: pathlib.Path) -> None:
    body = json.dumps(
        {
            "model": "kokoro",
            "input": text,
            "voice": voice,
            "speed": speed,
            "response_format": "mp3",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{KOKORO_URL}/v1/audio/speech",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        out_path.write_bytes(r.read())


def worker_loop() -> None:
    while True:
        job_id = JOB_QUEUE.get()
        try:
            run_job(job_id)
        except Exception as exc:
            with JOBS_LOCK:
                job = JOBS.get(job_id)
                if job:
                    job["status"] = "failed"
                    job["error"] = str(exc)
        finally:
            JOB_QUEUE.task_done()


def run_job(job_id: str) -> None:
    with JOBS_LOCK:
        job = JOBS[job_id]
        job["status"] = "running"
        chunks = list(job["chunks"])
        voice = job["voice"]
        speed = job["speed"]
        title = job["title"]
        author = job["author"]

    total = len(chunks)
    if total == 0:
        raise ValueError("No readable text found after parsing.")

    target_dir = AUDIOBOOKS_DIR / author / title
    target_dir.mkdir(parents=True, exist_ok=True)
    final_mp3 = target_dir / f"{title}.mp3"

    with tempfile.TemporaryDirectory(prefix="doc2audio-") as tmpdir:
        tmp = pathlib.Path(tmpdir)
        list_file = tmp / "concat.txt"
        lines: list[str] = []
        for idx, ch in enumerate(chunks, start=1):
            part = tmp / f"part_{idx:04d}.mp3"
            synthesize_chunk(ch, voice, speed, part)
            lines.append(f"file '{part.as_posix()}'")
            with JOBS_LOCK:
                JOBS[job_id]["done"] = idx
        list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out_tmp = tmp / "merged.mp3"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-c:a",
                "libmp3lame",
                "-q:a",
                "4",
                "-metadata",
                f"title={title}",
                "-metadata",
                f"artist={author}",
                "-metadata",
                f"album={title}",
                str(out_tmp),
            ],
            check=True,
        )
        shutil.move(str(out_tmp), str(final_mp3))
        os.chmod(final_mp3, 0o664)
        try:
            os.chown(target_dir.parent, 1000, 1000)
            os.chown(target_dir, 1000, 1000)
            os.chown(final_mp3, 1000, 1000)
        except PermissionError:
            pass

    with JOBS_LOCK:
        job = JOBS[job_id]
        job["status"] = "completed"
        job["output"] = str(final_mp3.relative_to(AUDIOBOOKS_DIR))
        job["size_kb"] = round(final_mp3.stat().st_size / 1024, 1)
        job.pop("chunks", None)


def render_page(message: str = "") -> bytes:
    voices = fetch_voices()
    voice_opts = "".join(
        f'<option value="{html.escape(v)}">{html.escape(v)}</option>' for v in voices
    )
    with JOBS_LOCK:
        recent_jobs = sorted(JOBS.values(), key=lambda j: j["created"], reverse=True)[:12]
    job_rows = "".join(
        f"<tr>"
        f"<td><strong>{html.escape(j['title'])}</strong><div class='sub'>{html.escape(j['author'])} · {html.escape(j['voice'])}</div></td>"
        f"<td><span class='pill {html.escape(j['status'])}'>{html.escape(j['status'])}</span></td>"
        f"<td class='mono'>{j['done']}/{j['total']} chunks</td>"
        f"<td class='sub'>{html.escape(j.get('output') or j.get('error') or 'in progress...')}</td>"
        f"</tr>"
        for j in recent_jobs
    ) or '<tr><td colspan="4" class="sub">No jobs yet in this session.</td></tr>'

    banner = f'<div class="banner">{html.escape(message)}</div>' if message else ""
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Doc2Audio · Kokoro TTS → Audiobookshelf</title>
<style>
  :root {{ color-scheme: dark; --bg:#0b0f14; --card:#111827; --line:#1f2937; --fg:#f1f5f9; --mut:#94a3b8; --acc:#38bdf8; --ok:#34d399; --bad:#f87171; --warn:#fbbf24; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Inter,ui-sans-serif,system-ui,sans-serif; background:var(--bg); color:var(--fg); padding:28px 18px; }}
  .wrap {{ max-width:860px; margin:0 auto; }}
  h1 {{ font-size:22px; margin:0 0 6px; }}
  .lead {{ color:var(--mut); font-size:13px; margin:0 0 20px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:20px; margin-bottom:18px; }}
  .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:12px; }}
  @media (max-width:640px) {{ .grid {{ grid-template-columns:1fr; }} }}
  label {{ display:block; font-size:12px; color:var(--mut); margin-bottom:5px; }}
  input, select, textarea {{ width:100%; background:#0b1220; border:1px solid #334155; border-radius:8px; color:var(--fg); padding:9px 11px; font:inherit; font-size:13.5px; }}
  textarea {{ min-height:140px; resize:vertical; }}
  button {{ background:var(--acc); color:#04121d; border:0; border-radius:8px; padding:10px 18px; font-weight:700; cursor:pointer; margin-top:12px; }}
  .banner {{ background:#0c2d48; border:1px solid #38bdf8; color:#bae6fd; padding:10px 14px; border-radius:8px; font-size:13px; margin-bottom:14px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:9px 8px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ color:var(--mut); font-size:11px; text-transform:uppercase; letter-spacing:.05em; }}
  .sub {{ color:var(--mut); font-size:12px; }}
  .mono {{ font-family:ui-monospace,monospace; font-size:12px; white-space:nowrap; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:600; }}
  .pill.completed {{ background:#064e3b; color:var(--ok); }}
  .pill.running, .pill.queued {{ background:#0c4a6e; color:var(--acc); }}
  .pill.failed {{ background:#450a0a; color:var(--bad); }}
  a {{ color:var(--acc); text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Doc2Audio → Audiobookshelf</h1>
  <p class="lead">Tailscale-only offline converter (Kokoro-FastAPI on OCI Mumbai ARM64). Saves finished MP3s straight into <code>/audiobooks/&lt;Author&gt;/&lt;Title&gt;/</code>.</p>
  {banner}
  <div class="card">
    <form method="POST" action="/convert" enctype="multipart/form-data">
      <div class="grid">
        <div><label>Title</label><input name="title" placeholder="e.g. Kubernetes Notes Ch 1" required/></div>
        <div><label>Author / Folder</label><input name="author" value="Notes"/></div>
        <div><label>Voice (Kokoro offline)</label><select name="voice">{voice_opts}</select></div>
        <div><label>Speed</label><input name="speed" type="number" step="0.05" min="0.7" max="1.5" value="1.0"/></div>
      </div>
      <div style="margin-bottom:12px;">
        <label>Upload file (.txt, .md, .pdf, .epub, .docx — max 25 MB)</label>
        <input type="file" name="file" accept=".txt,.md,.pdf,.epub,.docx"/>
      </div>
      <div>
        <label>Or paste text here (used if no file uploaded)</label>
        <textarea name="text" placeholder="Paste any article, notes, or chapter text..."></textarea>
      </div>
      <button type="submit">Convert to Audiobook (.mp3)</button>
    </form>
  </div>
  <div class="card">
    <h2 style="font-size:15px;margin:0 0 10px;">Recent Jobs <span class="sub">(updates live without clearing your form)</span></h2>
    <table>
      <thead><tr><th>Book</th><th>Status</th><th>Progress</th><th>Output / Note</th></tr></thead>
      <tbody id="jobs-body">{job_rows}</tbody>
    </table>
  </div>
</div>
<script>
function esc(s) {{
  return String(s ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
async function refreshJobs() {{
  try {{
    const r = await fetch('/api/jobs', {{cache:'no-store'}});
    if (!r.ok) return;
    const jobs = await r.json();
    const tb = document.getElementById('jobs-body');
    if (!jobs.length) {{
      tb.innerHTML = '<tr><td colspan="4" class="sub">No jobs yet in this session.</td></tr>';
      return;
    }}
    tb.innerHTML = jobs.map(j =>
      '<tr><td><strong>' + esc(j.title) + '</strong><div class="sub">' + esc(j.author) + ' · ' + esc(j.voice) + '</div></td>' +
      '<td><span class="pill ' + esc(j.status) + '">' + esc(j.status) + '</span></td>' +
      '<td class="mono">' + j.done + '/' + j.total + ' chunks</td>' +
      '<td class="sub">' + esc(j.output || j.error || 'in progress...') + '</td></tr>'
    ).join('');
  }} catch (_) {{}}
}}
setInterval(refreshJobs, 5000);
</script>
</body>
</html>"""
    return page.encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/healthz":
            self._send(200, b'{"ok":true}', "application/json")
            return
        if self.path.startswith("/api/jobs"):
            with JOBS_LOCK:
                data = [
                    {
                        "id": j["id"],
                        "title": j["title"],
                        "author": j["author"],
                        "voice": j["voice"],
                        "status": j["status"],
                        "done": j["done"],
                        "total": j["total"],
                        "output": j.get("output", ""),
                        "error": j.get("error", ""),
                    }
                    for j in sorted(JOBS.values(), key=lambda x: x["created"], reverse=True)[:12]
                ]
            self._send(200, json.dumps(data).encode("utf-8"), "application/json")
            return
        self._send(200, render_page())

    def do_POST(self) -> None:
        if self.path != "/convert":
            self._send(404, b"Not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0 or length > MAX_UPLOAD_BYTES:
            self._send(400, render_page("Invalid or oversized upload (max 25 MB)."))
            return
        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": self.headers.get("Content-Type", "")},
        )
        title = safe_segment(form.getfirst("title", ""), f"doc-{int(time.time())}")
        author = safe_segment(form.getfirst("author", ""), "Notes")
        voice = safe_segment(form.getfirst("voice", ""), "af_heart")
        try:
            speed = min(1.5, max(0.7, float(form.getfirst("speed", "1.0"))))
        except ValueError:
            speed = 1.0

        text = ""
        file_item = form["file"] if "file" in form else None
        if file_item is not None and getattr(file_item, "filename", ""):
            raw = file_item.file.read(MAX_UPLOAD_BYTES + 1)
            try:
                text = extract_text(file_item.filename, raw)
            except Exception as exc:
                self._send(400, render_page(f"Could not read file: {exc}"))
                return
        else:
            text = form.getfirst("text", "")

        chunks = chunk_text(text)
        if not chunks:
            self._send(400, render_page("No text found — paste text or upload a supported file."))
            return

        job_id = str(uuid.uuid4())[:8]
        with JOBS_LOCK:
            JOBS[job_id] = {
                "id": job_id,
                "title": title,
                "author": author,
                "voice": voice,
                "speed": speed,
                "status": "queued",
                "done": 0,
                "total": len(chunks),
                "chunks": chunks,
                "created": time.time(),
            }
        JOB_QUEUE.put(job_id)
        self._send(200, render_page(f'Queued "{title}" ({len(chunks)} chunks) using voice {voice}.'))


def main() -> None:
    AUDIOBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=worker_loop, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", 8090), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
