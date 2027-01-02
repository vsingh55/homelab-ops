#!/usr/bin/env python3
"""Tailscale-only document-to-audiobook converter with drop-folder ingestion and bilingual study mode.

High-level flow:
  - Extracts and cleans text from uploaded files or pasted input.
  - Splits large documents into multi-part chapters under /audiobooks/<Category>/<Title>/.
  - Synthesizes speech via offline Kokoro or optional online edge-tts with persistent chunk caching.
  - Watches /inbox/<Category>/ for automated background ingestion.
  - Supports a bilingual journal workflow that saves reading/vocab study notes and multi-speed audio tracks.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import email.parser
import email.policy
import html
import http.client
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
import urllib.error
import urllib.parse
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KOKORO_URL = os.environ.get("KOKORO_URL", "http://kokoro:8880").rstrip("/")
AUDIOBOOKS_DIR = pathlib.Path(os.environ.get("AUDIOBOOKS_DIR", "/audiobooks"))
WORK_DIR = pathlib.Path(os.environ.get("WORK_DIR", "/work"))
INBOX_DIR = pathlib.Path(os.environ.get("INBOX_DIR", "/inbox"))
INBOX_POLL_SECONDS = max(5, int(os.environ.get("INBOX_POLL_SECONDS", "15")))
DEFAULT_INBOX_ENGINE = (
    "edge-tts" if os.environ.get("DEFAULT_INBOX_ENGINE", "kokoro").lower() == "edge-tts" else "kokoro"
)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash").strip()
ABS_URL = os.environ.get("ABS_URL", "").rstrip("/")
ABS_API_TOKEN = os.environ.get("ABS_API_TOKEN", "").strip()
ABS_LIBRARY_ID = os.environ.get("ABS_LIBRARY_ID", "").strip()

JOBS_FILE = WORK_DIR / "jobs.json"
JOBS_ROOT = WORK_DIR / "jobs"
PREVIEWS_DIR = WORK_DIR / "previews"
SILENCE_DIR = WORK_DIR / "silence"

MAX_UPLOAD_BYTES = 50 * 1024 * 1024
KOKORO_CHUNK_CHARS = 500
EDGE_CHUNK_CHARS = 1800
NON_PDF_PART_CHARS = 14000
MAX_RETRIES = 4
RETRY_BACKOFF = (2, 5, 10, 20)

CATEGORIES = [
    "Notes",
    "Tech Books",
    "Tech Notes",
    "Standard Books",
    "Study Notes",
    "Articles",
    "Language Journal",
]
JOURNAL_CATEGORY_NAMES = {"language journal", "japanese journal"}
SUPPORTED_EXTS = {".txt", ".md", ".pdf", ".epub", ".docx"}
IGNORED_SUFFIXES = {".part", ".tmp", ".crdownload", ".swp"}

SAFE_RE = re.compile(r"[^A-Za-z0-9 _.-]+")

EDGE_VOICES = [
    ("en-US-AriaNeural", "US English · Aria (Female)"),
    ("en-US-JennyNeural", "US English · Jenny (Female)"),
    ("en-US-GuyNeural", "US English · Guy (Male)"),
    ("en-US-AndrewNeural", "US English · Andrew (Male)"),
    ("en-GB-SoniaNeural", "UK English · Sonia (Female)"),
    ("en-GB-RyanNeural", "UK English · Ryan (Male)"),
    ("en-IN-NeerjaNeural", "Indian English · Neerja (Female)"),
    ("en-IN-PrabhatNeural", "Indian English · Prabhat (Male)"),
    ("hi-IN-SwaraNeural", "Hindi · Swara (Female)"),
    ("hi-IN-MadhurNeural", "Hindi · Madhur (Male)"),
    ("ja-JP-NanamiNeural", "Japanese · Nanami (Female)"),
    ("ja-JP-KeitaNeural", "Japanese · Keita (Male)"),
]
EDGE_VOICE_IDS = {v[0] for v in EDGE_VOICES}

DEFAULT_KOKORO_VOICES = [
    "af_heart",
    "af_bella",
    "af_nova",
    "af_sky",
    "am_adam",
    "am_michael",
    "bf_emma",
    "bm_george",
    "hf_alpha",
    "hm_omega",
    "jf_alpha",
    "jm_kumo",
]

KOKORO_LANG_PREFIX = {
    "a": "US English",
    "b": "UK English",
    "e": "Spanish",
    "f": "French",
    "h": "Hindi",
    "i": "Italian",
    "j": "Japanese",
    "p": "Portuguese",
    "z": "Chinese",
}

JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.RLock()
JOB_QUEUE: queue.Queue[str] = queue.Queue()
CANCEL_EVENTS: dict[str, threading.Event] = {}
VOICES_CACHE: tuple[float, list[str]] = (0.0, [])
INBOX_SEEN_SIZES: dict[str, int] = {}
INBOX_INGESTED_COUNT = 0
KAKASI_INSTANCE = None
KAKASI_LOCK = threading.Lock()


def safe_segment(raw: str, fallback: str, max_len: int = 80) -> str:
    cleaned = SAFE_RE.sub("", (raw or "").strip()).strip(". ").replace("..", "")
    cleaned = re.sub(r"\s+", " ", cleaned)[:max_len]
    return cleaned or fallback


def set_ownership(path: pathlib.Path, is_dir: bool = False) -> None:
    try:
        os.chmod(path, 0o775 if is_dir else 0o664)
    except OSError:
        pass
    try:
        os.chown(path, 1000, 1000)
    except (PermissionError, OSError):
        pass


def concat_escape(path: pathlib.Path) -> str:
    return path.as_posix().replace("'", "'\\''")


def atomic_write_bytes(path: pathlib.Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def atomic_write_json(path: pathlib.Path, payload: object) -> None:
    atomic_write_bytes(path, json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8"))


def save_jobs() -> None:
    with JOBS_LOCK:
        atomic_write_json(JOBS_FILE, list(JOBS.values()))


def load_jobs() -> list[str]:
    resumable: list[str] = []
    if not JOBS_FILE.exists():
        return resumable
    try:
        items = json.loads(JOBS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return resumable
    with JOBS_LOCK:
        for item in items:
            jid = item.get("id")
            if not jid:
                continue
            JOBS[jid] = item
            if item.get("status") in {"queued", "running"}:
                manifest = JOBS_ROOT / jid / "manifest.json"
                if manifest.exists():
                    item["status"] = "queued"
                    item["error"] = ""
                    resumable.append(jid)
                else:
                    item["status"] = "failed"
                    item["error"] = "Interrupted before manifest was saved"
    return resumable


def trigger_abs_scan() -> None:
    if not (ABS_URL and ABS_API_TOKEN and ABS_LIBRARY_ID):
        return
    try:
        req = urllib.request.Request(
            f"{ABS_URL}/api/libraries/{urllib.parse.quote(ABS_LIBRARY_ID)}/scan",
            method="POST",
            headers={"Authorization": f"Bearer {ABS_API_TOKEN}"},
        )
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception:
        pass


def fetch_kokoro_voices() -> list[str]:
    global VOICES_CACHE
    now = time.time()
    if VOICES_CACHE[1] and (now - VOICES_CACHE[0]) < 600:
        return VOICES_CACHE[1]
    try:
        with urllib.request.urlopen(f"{KOKORO_URL}/v1/audio/voices", timeout=4) as r:
            data = json.loads(r.read().decode("utf-8"))
        voices = data.get("voices") or []
        out: list[str] = []
        for v in voices:
            vid = v.get("id") or v.get("name") if isinstance(v, dict) else v
            if vid:
                out.append(str(vid))
        if out:
            VOICES_CACHE = (now, sorted(set(out)))
            return VOICES_CACHE[1]
    except Exception:
        pass
    return VOICES_CACHE[1] or DEFAULT_KOKORO_VOICES


def parse_multipart_or_form(headers, raw_body: bytes) -> tuple[dict[str, str], dict[str, tuple[str, bytes]]]:
    """Parse multipart/form-data or urlencoded POST bodies using stdlib email parser."""
    fields: dict[str, str] = {}
    files: dict[str, tuple[str, bytes]] = {}
    ctype = headers.get("Content-Type", "")
    if "multipart/form-data" in ctype.lower():
        msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(
            f"Content-Type: {ctype}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1") + raw_body
        )
        if msg.is_multipart():
            for part in msg.iter_parts():
                name = part.get_param("name", header="content-disposition")
                if not name:
                    continue
                filename = part.get_filename()
                payload = part.get_payload(decode=True) or b""
                if filename:
                    files[name] = (filename, payload)
                else:
                    charset = part.get_content_charset() or "utf-8"
                    fields[name] = payload.decode(charset, errors="replace")
    else:
        parsed = urllib.parse.parse_qs(raw_body.decode("utf-8", errors="replace"), keep_blank_values=True)
        for k, vals in parsed.items():
            fields[k] = vals[0] if vals else ""
    return fields, files


def _boilerplate_key(line: str) -> str:
    low = re.sub(r"\s+", " ", line.strip().lower())
    # Only collapse page numbers on lines that already look like headers/footers
    if re.search(r"(www\.|\.(com|org|net|io|dev|edu)\b|^page\s+\d+(\s*(of|/)\s*\d+)?$|©|copyright|all rights reserved)", low):
        return re.sub(r"\b\d+\b", "#", low)
    return low


def clean_pdf_pages(page_texts: list[str]) -> list[str]:
    """Remove repeated headers/footers, bare page numbers, and standalone URL lines."""
    norm_counts: dict[str, int] = {}
    for txt in page_texts:
        seen_on_page: set[str] = set()
        for line in txt.splitlines():
            s = line.strip()
            if not s:
                continue
            key = _boilerplate_key(s)
            if len(key) <= 90 and key not in seen_on_page:
                seen_on_page.add(key)
                norm_counts[key] = norm_counts.get(key, 0) + 1

    min_repeat = max(3, int(len(page_texts) * 0.25)) if len(page_texts) >= 6 else 999999
    cleaned_pages: list[str] = []
    for txt in page_texts:
        kept: list[str] = []
        for line in txt.splitlines():
            s = line.strip()
            if not s:
                kept.append("")
                continue
            if re.fullmatch(r"[\d\s/\-|]+", s):
                continue
            if re.fullmatch(r"(https?://|www\.)\S+", s, re.I):
                continue
            key = _boilerplate_key(s)
            if norm_counts.get(key, 0) >= min_repeat and len(s) <= 90:
                continue
            s = re.sub(r"https?://\S+", "", s)
            s = re.sub(r"\s{2,}", " ", s).strip()
            if s:
                kept.append(s)
        cleaned_pages.append("\n".join(kept))
    return cleaned_pages


def _flatten_pdf_outline(reader, outline, out: list[tuple[int, str]]) -> None:
    for item in outline:
        if isinstance(item, list):
            _flatten_pdf_outline(reader, item, out)
            continue
        try:
            idx = reader.get_destination_page_number(item)
            title = str(getattr(item, "title", "") or "").strip()
            if idx is not None and 0 <= idx < len(reader.pages) and title:
                out.append((idx, safe_segment(title, f"Chapter {len(out) + 1}", 50)))
        except Exception:
            continue


def extract_parts(
    filename: str,
    payload: bytes,
    split_mode: str = "auto",
    pages_per_part: int = 12,
) -> list[tuple[str, str]]:
    """Extract document content as a list of (part_label, text) tuples."""
    ext = pathlib.Path(filename or "").suffix.lower()
    pages_per_part = min(50, max(3, int(pages_per_part or 12)))

    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(payload))
        raw_pages = [(p.extract_text() or "") for p in reader.pages]
        pages = clean_pdf_pages(raw_pages)
        total_pages = len(pages)
        if total_pages == 0:
            return []

        if split_mode == "single":
            return [("Complete", "\n\n".join(pages))]

        if split_mode == "auto":
            raw_chapters: list[tuple[int, str]] = []
            try:
                if reader.outline:
                    _flatten_pdf_outline(reader, reader.outline, raw_chapters)
            except Exception:
                raw_chapters = []
            dedup: list[tuple[int, str]] = []
            seen_idx: set[int] = set()
            for idx, title in sorted(raw_chapters, key=lambda x: x[0]):
                if idx not in seen_idx:
                    seen_idx.add(idx)
                    dedup.append((idx, title))
            if 2 <= len(dedup) <= 60 and (total_pages / len(dedup)) >= 2:
                parts: list[tuple[str, str]] = []
                for i, (start, label) in enumerate(dedup):
                    end = dedup[i + 1][0] if i + 1 < len(dedup) else total_pages
                    body = "\n\n".join(pages[start:end]).strip()
                    if body:
                        parts.append((label, body))
                if len(parts) >= 2:
                    return parts

        parts = []
        for start in range(0, total_pages, pages_per_part):
            end = min(total_pages, start + pages_per_part)
            body = "\n\n".join(pages[start:end]).strip()
            if body:
                parts.append((f"Pages {start + 1}-{end}", body))
        return parts

    if ext in {".txt", ".md", ""}:
        text = payload.decode("utf-8", errors="replace")
    elif ext == ".docx":
        import docx

        doc = docx.Document(io.BytesIO(payload))
        text = "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
    elif ext == ".epub":
        import ebooklib
        from bs4 import BeautifulSoup
        from ebooklib import epub

        with tempfile.NamedTemporaryFile(suffix=".epub") as tmp:
            tmp.write(payload)
            tmp.flush()
            book = epub.read_epub(tmp.name)
        epub_parts: list[tuple[str, str]] = []
        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            soup = BeautifulSoup(item.get_content(), "html.parser")
            txt = soup.get_text("\n", strip=True)
            if len(txt) < 40:
                continue
            heading = soup.find(["h1", "h2", "title"])
            label = safe_segment(heading.get_text(" ", strip=True) if heading else "", f"Section {len(epub_parts) + 1}", 50)
            epub_parts.append((label, txt))
        if split_mode == "single" or len(epub_parts) <= 1:
            return [("Complete", "\n\n".join(t for _, t in epub_parts))]
        return epub_parts
    else:
        raise ValueError(f"Unsupported file type: {ext or '(none)'}. Use .txt, .md, .pdf, .epub, or .docx.")

    text = text.strip()
    if not text:
        return []
    if split_mode == "single" or len(text) <= NON_PDF_PART_CHARS:
        return [("Complete", text)]

    paras = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    parts = []
    cur: list[str] = []
    cur_len = 0
    for p in paras:
        if cur and cur_len + len(p) > NON_PDF_PART_CHARS:
            parts.append((f"Part {len(parts) + 1:02d}", "\n\n".join(cur)))
            cur = [p]
            cur_len = len(p)
        else:
            cur.append(p)
            cur_len += len(p) + 2
    if cur:
        parts.append((f"Part {len(parts) + 1:02d}", "\n\n".join(cur)))
    return parts


def chunk_text(text: str, max_len: int) -> list[str]:
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: list[str] = []
    cur = ""
    for para in paragraphs:
        sentences = re.split(r"(?<=[.!?。！？])\s*", para.replace("\n", " "))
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


def get_silence_mp3(duration_ms: int) -> pathlib.Path:
    SILENCE_DIR.mkdir(parents=True, exist_ok=True)
    path = SILENCE_DIR / f"sil_{duration_ms}ms.mp3"
    if not path.exists() or path.stat().st_size == 0:
        secs = max(0.1, duration_ms / 1000.0)
        tmp = path.with_suffix(".tmp.mp3")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=24000:cl=mono",
                "-t",
                f"{secs:.2f}",
                "-c:a",
                "libmp3lame",
                "-q:a",
                "6",
                str(tmp),
            ],
            check=True,
        )
        os.replace(tmp, path)
    return path


def _kokoro_request(text: str, voice: str, speed: float) -> bytes:
    payload = {
        "model": "kokoro",
        "input": text,
        "voice": voice,
        "speed": speed,
        "response_format": "mp3",
        "stream": False,
    }
    if voice and voice[0].lower() in KOKORO_LANG_PREFIX:
        payload["lang_code"] = voice[0].lower()
    req = urllib.request.Request(
        f"{KOKORO_URL}/v1/audio/speech",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    if len(data) < 256:
        raise RuntimeError(f"Empty/short audio response ({len(data)} bytes)")
    return data


async def _edge_request_async(text: str, voice: str, speed: float, out_path: pathlib.Path) -> None:
    import edge_tts

    pct = int(round((speed - 1.0) * 100))
    rate = f"{pct:+d}%"
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(str(out_path))


def synthesize_chunk(
    engine: str,
    text: str,
    voice: str,
    speed: float,
    out_path: pathlib.Path,
    cancel_event: threading.Event | None = None,
) -> None:
    """Synthesize one text chunk with retry/backoff and atomic output write."""
    if out_path.exists() and out_path.stat().st_size >= 256:
        return
    last_err: Exception | None = None
    tmp = out_path.with_suffix(".tmp.mp3")
    for attempt in range(MAX_RETRIES):
        if cancel_event and cancel_event.is_set():
            raise InterruptedError("Cancelled by user")
        try:
            if engine == "edge-tts":
                asyncio.run(_edge_request_async(text, voice, speed, tmp))
                if not tmp.exists() or tmp.stat().st_size < 256:
                    raise RuntimeError("edge-tts produced empty output")
                os.replace(tmp, out_path)
            else:
                data = _kokoro_request(text, voice, speed)
                atomic_write_bytes(out_path, data)
            return
        except (
            http.client.IncompleteRead,
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
            OSError,
            RuntimeError,
        ) as exc:
            last_err = exc
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass
            if attempt < MAX_RETRIES - 1:
                delay = RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)]
                time.sleep(delay)
    raise RuntimeError(f"Synthesis failed after {MAX_RETRIES} attempts: {last_err}")


def merge_mp3_files(
    inputs: list[pathlib.Path],
    out_mp3: pathlib.Path,
    title: str,
    artist: str,
    album: str,
    track: str = "",
) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as lf:
        for p in inputs:
            lf.write(f"file '{concat_escape(p)}'\n")
        list_path = pathlib.Path(lf.name)
    tmp_out = out_mp3.with_suffix(".tmp.mp3")
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_path),
        "-ar",
        "24000",
        "-ac",
        "1",
        "-c:a",
        "libmp3lame",
        "-q:a",
        "4",
        "-metadata",
        f"title={title}",
        "-metadata",
        f"artist={artist}",
        "-metadata",
        f"album={album}",
    ]
    if track:
        cmd.extend(["-metadata", f"track={track}"])
    cmd.append(str(tmp_out))
    try:
        subprocess.run(cmd, check=True)
        os.replace(tmp_out, out_mp3)
        set_ownership(out_mp3, is_dir=False)
    finally:
        list_path.unlink(missing_ok=True)
        tmp_out.unlink(missing_ok=True)


def get_kakasi():
    global KAKASI_INSTANCE
    with KAKASI_LOCK:
        if KAKASI_INSTANCE is None:
            import pykakasi

            KAKASI_INSTANCE = pykakasi.kakasi()
        return KAKASI_INSTANCE


def analyze_japanese_text(ja_text: str) -> tuple[str, str, list[dict]]:
    """Return (hiragana, romaji, token_list) offline via pykakasi."""
    kks = get_kakasi()
    converted = kks.convert(ja_text)
    hira = "".join(item.get("hira", "") for item in converted)
    romaji = " ".join(item.get("hepburn", "") for item in converted if item.get("hepburn", "").strip())
    tokens: list[dict] = []
    seen: set[str] = set()
    for item in converted:
        orig = item.get("orig", "").strip()
        hr = item.get("hira", "").strip()
        rm = item.get("hepburn", "").strip()
        if not orig or re.fullmatch(r"[\s。、！？,.!?「」『』()（）・\-]+", orig):
            continue
        if len(orig) == 1 and orig in {"は", "が", "を", "に", "で", "と", "の", "も", "へ", "や", "か"}:
            continue
        if orig not in seen:
            seen.add(orig)
            tokens.append({"word": orig, "reading": hr, "romaji": rm})
    return hira, romaji, tokens


def _translate_google_free(text: str) -> str:
    q = urllib.parse.urlencode({"client": "gtx", "sl": "en", "tl": "ja", "dt": "t", "q": text})
    req = urllib.request.Request(f"https://translate.googleapis.com/translate_a/single?{q}")
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    return "".join(seg[0] for seg in (data[0] or []) if seg and seg[0]).strip()


def _translate_mymemory_free(text: str) -> str:
    q = urllib.parse.urlencode({"q": text, "langpair": "en|ja"})
    req = urllib.request.Request(f"https://api.mymemory.translated.net/get?{q}")
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    return str((data.get("responseData") or {}).get("translatedText") or "").strip()


def _translate_with_gemini(lines: list[str], jlpt_level: str) -> dict | None:
    if not GEMINI_API_KEY:
        return None
    prompt = (
        f"You are a Japanese tutor. Translate and adapt these daily journal lines into natural {jlpt_level} Japanese.\n"
        "Return strict JSON with keys:\n"
        '  "entries": [{"en": "...", "ja": "...", "kana": "...", "romaji": "..."}],\n'
        '  "vocab": [{"word": "...", "reading": "...", "meaning": "...", "level": "..."}],\n'
        '  "grammar": [{"pattern": "...", "explanation": "...", "example": "..."}]\n'
        "Input lines:\n" + "\n".join(lines)
    )
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
    ).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{urllib.parse.quote(GEMINI_MODEL)}:generateContent?key={urllib.parse.quote(GEMINI_API_KEY)}"
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        resp = json.loads(r.read().decode("utf-8"))
    txt = resp["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(txt)


def build_journal_package(raw_text: str, jlpt_level: str, mode: str) -> dict:
    """Build structured bilingual entries, readings, tokens, and optional grammar notes."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("Journal entry is empty.")

    if mode == "provided-ja":
        entries = []
        all_tokens: list[dict] = []
        seen_w: set[str] = set()
        for ln in lines:
            if "|" in ln:
                en_part, ja_part = [x.strip() for x in ln.split("|", 1)]
            else:
                en_part, ja_part = "", ln
            kana, romaji, toks = analyze_japanese_text(ja_part)
            entries.append({"en": en_part, "ja": ja_part, "kana": kana, "romaji": romaji})
            for t in toks:
                if t["word"] not in seen_w:
                    seen_w.add(t["word"])
                    all_tokens.append(t)
        return {
            "source": "offline-provided",
            "jlpt_level": jlpt_level,
            "entries": entries,
            "vocab": [{"word": t["word"], "reading": t["reading"], "meaning": "", "level": ""} for t in all_tokens[:40]],
            "grammar": [],
        }

    if GEMINI_API_KEY:
        try:
            llm = _translate_with_gemini(lines, jlpt_level)
            if llm and isinstance(llm.get("entries"), list) and llm["entries"]:
                llm["source"] = "gemini-llm"
                llm["jlpt_level"] = jlpt_level
                return llm
        except Exception:
            pass

    entries = []
    all_tokens = []
    seen_w = set()
    for ln in lines:
        ja = ""
        try:
            ja = _translate_google_free(ln)
        except Exception:
            pass
        if not ja:
            try:
                ja = _translate_mymemory_free(ln)
            except Exception as exc:
                raise RuntimeError(f"Translation unavailable: {exc}")
        kana, romaji, toks = analyze_japanese_text(ja)
        entries.append({"en": ln, "ja": ja, "kana": kana, "romaji": romaji})
        for t in toks:
            if t["word"] not in seen_w:
                seen_w.add(t["word"])
                all_tokens.append(t)

    return {
        "source": "free-online-translate + offline-pykakasi",
        "jlpt_level": jlpt_level,
        "entries": entries,
        "vocab": [{"word": t["word"], "reading": t["reading"], "meaning": t["romaji"], "level": ""} for t in all_tokens[:40]],
        "grammar": [],
    }


def render_journal_markdown(title: str, pkg: dict) -> str:
    src = pkg.get("source", "")
    note = (
        "\n> Note: Readings generated offline via `pykakasi`; double-check context-dependent kanji (e.g. 今日は = kyō wa)."
        if "pykakasi" in src
        else ""
    )
    lines = [
        f"# {title} ({pkg.get('jlpt_level', 'N5')})",
        "",
        f"*Generated via: `{src}`*{note}",
        "",
        "## Sentences",
        "",
    ]
    for i, e in enumerate(pkg.get("entries", []), start=1):
        lines.append(f"### {i}.")
        if e.get("en"):
            lines.append(f"- **EN:** {e['en']}")
        lines.append(f"- **JA:** {e.get('ja', '')}")
        lines.append(f"- **Kana:** {e.get('kana', '')}")
        lines.append(f"- **Romaji:** {e.get('romaji', '')}")
        lines.append("")

    vocab = pkg.get("vocab") or []
    if vocab:
        lines.extend(["## Vocabulary / Tokens", "", "| Word | Reading | Meaning / Romaji | Level |", "| :--- | :--- | :--- | :--- |"])
        for v in vocab:
            lines.append(f"| {v.get('word', '')} | {v.get('reading', '')} | {v.get('meaning', '')} | {v.get('level', '')} |")
        lines.append("")

    grammar = pkg.get("grammar") or []
    if grammar:
        lines.extend(["## Grammar Notes", ""])
        for g in grammar:
            lines.append(f"- **{g.get('pattern', '')}:** {g.get('explanation', '')} *(e.g. {g.get('example', '')})*")
        lines.append("")
    return "\n".join(lines)


def queue_document_job(
    title: str,
    category: str,
    engine: str,
    voice: str,
    speed: float,
    parts: list[tuple[str, str]],
    source_label: str = "web",
) -> dict:
    job_id = str(uuid.uuid4())[:8]
    max_chars = EDGE_CHUNK_CHARS if engine == "edge-tts" else KOKORO_CHUNK_CHARS
    part_specs = []
    total_chunks = 0
    for idx, (label, text) in enumerate(parts, start=1):
        chunks = chunk_text(text, max_chars)
        if not chunks:
            continue
        safe_label = safe_segment(label, f"Part {idx:02d}", 48)
        part_specs.append({"index": len(part_specs) + 1, "label": safe_label, "chunks": chunks})
        total_chunks += len(chunks)
    if not part_specs:
        raise ValueError("No readable text found after parsing.")

    job_dir = JOBS_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(job_dir / "manifest.json", {"kind": "document", "parts": part_specs})

    job = {
        "id": job_id,
        "kind": "document",
        "title": title,
        "author": category,
        "engine": engine,
        "voice": voice,
        "speed": speed,
        "status": "queued",
        "done": 0,
        "total": total_chunks,
        "parts_done": 0,
        "parts_total": len(part_specs),
        "source": source_label,
        "output": "",
        "error": "",
        "created": time.time(),
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
        CANCEL_EVENTS[job_id] = threading.Event()
    save_jobs()
    JOB_QUEUE.put(job_id)
    return job


def queue_journal_job(
    title: str,
    category: str,
    jlpt_level: str,
    mode: str,
    engine: str,
    ja_voice: str,
    en_voice: str,
    raw_text: str,
    source_label: str = "web",
) -> dict:
    job_id = str(uuid.uuid4())[:8]
    job_dir = JOBS_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(
        job_dir / "manifest.json",
        {
            "kind": "journal",
            "jlpt_level": jlpt_level,
            "mode": mode,
            "ja_voice": ja_voice,
            "en_voice": en_voice,
            "raw_text": raw_text,
        },
    )
    job = {
        "id": job_id,
        "kind": "journal",
        "title": title,
        "author": category,
        "engine": engine,
        "voice": ja_voice,
        "speed": 1.0,
        "status": "queued",
        "done": 0,
        "total": 1,
        "parts_done": 0,
        "parts_total": 3,
        "source": source_label,
        "output": "",
        "error": "",
        "created": time.time(),
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
        CANCEL_EVENTS[job_id] = threading.Event()
    save_jobs()
    JOB_QUEUE.put(job_id)
    return job


def _run_document_job(job_id: str, job: dict, manifest: dict, cancel_event: threading.Event) -> None:
    parts = manifest["parts"]
    total_parts = len(parts)
    category = job["author"]
    title = job["title"]
    engine = job["engine"]
    voice = job["voice"]
    speed = float(job["speed"])
    target_dir = AUDIOBOOKS_DIR / category / title
    target_dir.mkdir(parents=True, exist_ok=True)
    set_ownership(target_dir.parent, is_dir=True)
    set_ownership(target_dir, is_dir=True)

    job_dir = JOBS_ROOT / job_id
    done_total = 0
    for part in parts:
        pidx = part["index"]
        label = part["label"]
        chunks = part["chunks"]
        part_dir = job_dir / f"part_{pidx:02d}"
        part_dir.mkdir(parents=True, exist_ok=True)
        chunk_paths: list[pathlib.Path] = []
        for cidx, text in enumerate(chunks, start=1):
            if cancel_event.is_set():
                raise InterruptedError("Cancelled by user")
            cpath = part_dir / f"chunk_{cidx:04d}.mp3"
            synthesize_chunk(engine, text, voice, speed, cpath, cancel_event)
            chunk_paths.append(cpath)
            done_total += 1
            with JOBS_LOCK:
                job["done"] = done_total
            if cidx == 1 or cidx % 3 == 0 or cidx == len(chunks):
                save_jobs()

        if total_parts == 1:
            out_name = f"{title}.mp3"
            track_title = title
        else:
            out_name = f"Part {pidx:02d} - {label}.mp3"
            track_title = f"Part {pidx:02d} - {label}"
        out_mp3 = target_dir / out_name
        merge_mp3_files(
            chunk_paths,
            out_mp3,
            title=track_title,
            artist=category,
            album=title,
            track=f"{pidx}/{total_parts}",
        )
        with JOBS_LOCK:
            job["parts_done"] = pidx
            job["output"] = f"{category}/{title}/ ({pidx}/{total_parts} parts ready)"
        save_jobs()
        trigger_abs_scan()

    with JOBS_LOCK:
        job["status"] = "completed"
        job["output"] = f"{category}/{title}/ ({total_parts} MP3{'s' if total_parts > 1 else ''})"
    save_jobs()


def _run_journal_job(job_id: str, job: dict, manifest: dict, cancel_event: threading.Event) -> None:
    job_dir = JOBS_ROOT / job_id
    pkg_file = job_dir / "journal.json"
    if pkg_file.exists():
        pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    else:
        pkg = build_journal_package(manifest["raw_text"], manifest["jlpt_level"], manifest["mode"])
        atomic_write_json(pkg_file, pkg)

    entries = pkg.get("entries") or []
    if not entries:
        raise ValueError("No translated journal lines produced.")

    category = job["author"]
    title = job["title"]
    engine = job["engine"]
    ja_voice = manifest["ja_voice"]
    en_voice = manifest["en_voice"]
    target_dir = AUDIOBOOKS_DIR / category / title
    target_dir.mkdir(parents=True, exist_ok=True)
    set_ownership(target_dir.parent, is_dir=True)
    set_ownership(target_dir, is_dir=True)

    md_text = render_journal_markdown(title, pkg)
    notes_path = target_dir / "study-sheet.md"
    notes_path.write_text(md_text, encoding="utf-8")
    set_ownership(notes_path, is_dir=False)

    # Track 1: slow JA + pauses, Track 2: natural JA, Track 3: EN -> JA -> repeat JA
    total_steps = len(entries) * 3
    with JOBS_LOCK:
        job["total"] = total_steps
        job["done"] = 0
    save_jobs()

    sil_short = get_silence_mp3(1200)
    sil_repeat = get_silence_mp3(2200)
    audio_dir = job_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    slow_seq: list[pathlib.Path] = []
    nat_seq: list[pathlib.Path] = []
    bi_seq: list[pathlib.Path] = []
    done = 0

    for i, e in enumerate(entries, start=1):
        ja = (e.get("ja") or "").strip()
        en = (e.get("en") or "").strip()
        if not ja:
            continue

        p_slow = audio_dir / f"ja_slow_{i:03d}.mp3"
        synthesize_chunk(engine, ja, ja_voice, 0.75, p_slow, cancel_event)
        slow_seq.extend([p_slow, sil_repeat])
        done += 1

        p_nat = audio_dir / f"ja_nat_{i:03d}.mp3"
        synthesize_chunk(engine, ja, ja_voice, 1.0, p_nat, cancel_event)
        nat_seq.extend([p_nat, sil_short])
        done += 1

        if en:
            p_en = audio_dir / f"en_{i:03d}.mp3"
            synthesize_chunk(engine, en, en_voice, 1.0, p_en, cancel_event)
            bi_seq.extend([p_en, sil_short, p_nat, sil_repeat, p_nat, sil_short])
        else:
            bi_seq.extend([p_slow, sil_short, p_nat, sil_repeat])
        done += 1

        with JOBS_LOCK:
            job["done"] = done
        save_jobs()

    merge_mp3_files(slow_seq, target_dir / "01 - Slow Shadowing.mp3", "01 - Slow Shadowing", category, title, "1/3")
    with JOBS_LOCK:
        job["parts_done"] = 1
    save_jobs()
    merge_mp3_files(nat_seq, target_dir / "02 - Natural Listening.mp3", "02 - Natural Listening", category, title, "2/3")
    with JOBS_LOCK:
        job["parts_done"] = 2
    save_jobs()
    merge_mp3_files(bi_seq, target_dir / "03 - Bilingual Drill.mp3", "03 - Bilingual Drill", category, title, "3/3")

    with JOBS_LOCK:
        job["status"] = "completed"
        job["parts_done"] = 3
        job["output"] = f"{category}/{title}/ (3 tracks + study sheet)"
    save_jobs()
    trigger_abs_scan()


def worker_loop() -> None:
    while True:
        job_id = JOB_QUEUE.get()
        try:
            with JOBS_LOCK:
                job = JOBS.get(job_id)
                if not job or job.get("status") == "cancelled":
                    continue
                cancel_event = CANCEL_EVENTS.setdefault(job_id, threading.Event())
                if cancel_event.is_set():
                    job["status"] = "cancelled"
                    continue
                job["status"] = "running"
                job["error"] = ""
            save_jobs()
            manifest_path = JOBS_ROOT / job_id / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("kind") == "journal":
                _run_journal_job(job_id, job, manifest, cancel_event)
            else:
                _run_document_job(job_id, job, manifest, cancel_event)
        except InterruptedError:
            with JOBS_LOCK:
                if job_id in JOBS:
                    JOBS[job_id]["status"] = "cancelled"
                    JOBS[job_id]["error"] = "Cancelled"
            save_jobs()
        except Exception as exc:
            with JOBS_LOCK:
                if job_id in JOBS:
                    JOBS[job_id]["status"] = "failed"
                    JOBS[job_id]["error"] = str(exc)[:300]
            save_jobs()
        finally:
            JOB_QUEUE.task_done()


def inbox_watcher_loop() -> None:
    global INBOX_INGESTED_COUNT
    done_dir = INBOX_DIR / "done"
    failed_dir = INBOX_DIR / "failed"
    for cat in CATEGORIES:
        d = INBOX_DIR / cat
        d.mkdir(parents=True, exist_ok=True)
        set_ownership(d, is_dir=True)
    done_dir.mkdir(parents=True, exist_ok=True)
    failed_dir.mkdir(parents=True, exist_ok=True)
    set_ownership(done_dir, is_dir=True)
    set_ownership(failed_dir, is_dir=True)

    while True:
        time.sleep(INBOX_POLL_SECONDS)
        try:
            for path in sorted(INBOX_DIR.rglob("*")):
                if not path.is_file():
                    continue
                rel = path.relative_to(INBOX_DIR)
                if not rel.parts or rel.parts[0] in {"done", "failed"}:
                    continue
                if any(part.startswith(".") for part in rel.parts):
                    continue
                if path.suffix.lower() in IGNORED_SUFFIXES or path.suffix.lower() not in SUPPORTED_EXTS:
                    continue
                key = str(path)
                size = path.stat().st_size
                if size <= 0 or size > MAX_UPLOAD_BYTES:
                    continue
                # Wait until file size is stable across two polls
                if INBOX_SEEN_SIZES.get(key) != size:
                    INBOX_SEEN_SIZES[key] = size
                    continue
                INBOX_SEEN_SIZES.pop(key, None)

                category = safe_segment(rel.parts[0], "Notes") if len(rel.parts) > 1 else "Notes"
                title = safe_segment(path.stem, f"doc-{int(time.time())}")
                stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
                try:
                    raw = path.read_bytes()
                    if category.lower() in JOURNAL_CATEGORY_NAMES and path.suffix.lower() in {".txt", ".md"}:
                        text = raw.decode("utf-8", errors="replace")
                        jtitle = f"{dt.date.today().isoformat()} - {title}"
                        queue_journal_job(
                            title=jtitle,
                            category=category,
                            jlpt_level="N4",
                            mode="auto",
                            engine="edge-tts" if DEFAULT_INBOX_ENGINE == "edge-tts" else "kokoro",
                            ja_voice="ja-JP-NanamiNeural" if DEFAULT_INBOX_ENGINE == "edge-tts" else "jf_alpha",
                            en_voice="en-US-AriaNeural" if DEFAULT_INBOX_ENGINE == "edge-tts" else "af_heart",
                            raw_text=text,
                            source_label="inbox",
                        )
                    else:
                        parts = extract_parts(path.name, raw, split_mode="auto", pages_per_part=12)
                        voice = "en-US-AriaNeural" if DEFAULT_INBOX_ENGINE == "edge-tts" else "af_heart"
                        queue_document_job(
                            title=title,
                            category=category,
                            engine=DEFAULT_INBOX_ENGINE,
                            voice=voice,
                            speed=1.0,
                            parts=parts,
                            source_label="inbox",
                        )
                    shutil.move(str(path), str(done_dir / f"{stamp}_{path.name}"))
                    INBOX_INGESTED_COUNT += 1
                except Exception:
                    shutil.move(str(path), str(failed_dir / f"{stamp}_{path.name}"))
        except Exception:
            pass


def preview_sample_text(voice: str) -> str:
    vl = (voice or "").lower()
    if vl.startswith(("ja-", "jf_", "jm_")):
        return "こんにちは。今日の勉強を始めましょう。とても聞きやすい声ですね。"
    if vl.startswith(("hi-", "hf_", "hm_")):
        return "नमस्ते, यह एक छोटा ऑडियो परीक्षण है।"
    return "Hello! This is a quick preview of how this voice reads your books and notes."


def get_or_build_preview(engine: str, voice: str) -> pathlib.Path:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    safe_eng = "edge-tts" if engine == "edge-tts" else "kokoro"
    safe_v = safe_segment(voice, "af_heart", 48)
    out = PREVIEWS_DIR / f"{safe_eng}__{safe_v}.mp3"
    if out.exists() and out.stat().st_size >= 256:
        return out
    synthesize_chunk(safe_eng, preview_sample_text(safe_v), safe_v, 1.0, out)
    return out


def render_journal_page(job_id: str) -> tuple[int, bytes]:
    pkg_file = JOBS_ROOT / job_id / "journal.json"
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not pkg_file.exists() or not job:
        return 404, b"<h3>Study sheet not ready yet or job not found.</h3>"
    pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
    rows = "".join(
        f"<div class='entry'><div class='idx'>{i}</div><div>"
        + (f"<div class='en'>{html.escape(e.get('en',''))}</div>" if e.get("en") else "")
        + f"<div class='ja'>{html.escape(e.get('ja',''))}</div>"
        f"<div class='kana'>{html.escape(e.get('kana',''))}</div>"
        f"<div class='rm'>{html.escape(e.get('romaji',''))}</div>"
        f"<div class='practice'></div>"
        f"</div></div>"
        for i, e in enumerate(pkg.get("entries") or [], start=1)
    )
    vocab_rows = "".join(
        f"<tr><td class='jp'>{html.escape(v.get('word',''))}</td><td>{html.escape(v.get('reading',''))}</td>"
        f"<td>{html.escape(v.get('meaning',''))}</td><td>{html.escape(v.get('level',''))}</td></tr>"
        for v in (pkg.get("vocab") or [])
    )
    grammar_html = ""
    if pkg.get("grammar"):
        grammar_html = "<h2>Grammar Notes</h2><ul>" + "".join(
            f"<li><strong>{html.escape(g.get('pattern',''))}</strong>: {html.escape(g.get('explanation',''))}"
            f" <span class='sub'>({html.escape(g.get('example',''))})</span></li>"
            for g in pkg["grammar"]
        ) + "</ul>"
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{html.escape(job['title'])} · Study Sheet</title>
<style>
  body {{ font-family:Inter,ui-sans-serif,system-ui,sans-serif; background:#0b0f14; color:#f1f5f9; max-width:900px; margin:0 auto; padding:24px; }}
  .entry {{ display:flex; gap:14px; border-bottom:1px solid #1f2937; padding:14px 0; }}
  .idx {{ color:#38bdf8; font-weight:700; min-width:24px; }}
  .ja {{ font-size:21px; font-weight:600; margin:4px 0; }}
  .kana {{ color:#93c5fd; font-size:14px; }}
  .rm {{ color:#94a3b8; font-size:12.5px; margin-top:2px; }}
  .en {{ color:#cbd5e1; font-size:13.5px; }}
  .practice {{ display:none; border-bottom:1px dashed #64748b; height:28px; margin-top:8px; }}
  table {{ width:100%; border-collapse:collapse; margin-top:10px; font-size:13px; }}
  th,td {{ border-bottom:1px solid #1f2937; padding:7px 8px; text-align:left; }}
  .jp {{ font-size:16px; }}
  .sub {{ color:#94a3b8; font-size:12px; }}
  a, button {{ color:#38bdf8; background:none; border:1px solid #334155; padding:6px 12px; border-radius:8px; text-decoration:none; cursor:pointer; }}
  @media print {{
    body {{ background:#fff; color:#000; }}
    .noprint {{ display:none; }}
    .kana {{ color:#333; }}
    .practice {{ display:block; }}
  }}
</style>
</head>
<body>
  <div class="noprint" style="display:flex;gap:10px;margin-bottom:16px;">
    <a href="/">← Back</a>
    <button onclick="window.print()">Print Handwriting Sheet</button>
  </div>
  <h1>{html.escape(job['title'])} <span class="sub">({html.escape(pkg.get('jlpt_level','N5'))} · {html.escape(pkg.get('source',''))})</span></h1>
  {rows}
  <h2>Vocabulary / Tokens</h2>
  <table><thead><tr><th>Word</th><th>Reading</th><th>Meaning / Romaji</th><th>Level</th></tr></thead><tbody>{vocab_rows}</tbody></table>
  {grammar_html}
</body></html>"""
    return 200, page.encode("utf-8")


def render_page(message: str = "") -> bytes:
    kokoro_voices = fetch_kokoro_voices()
    grouped_kokoro: dict[str, list[str]] = {}
    for v in kokoro_voices:
        grp = KOKORO_LANG_PREFIX.get(v[0].lower(), "Other") if v else "Other"
        grouped_kokoro.setdefault(grp, []).append(v)

    kokoro_json = json.dumps(
        [{"id": v, "label": f"{KOKORO_LANG_PREFIX.get(v[0].lower(), 'Other')} · {v}"} for v in kokoro_voices]
    )
    edge_json = json.dumps([{"id": vid, "label": lbl} for vid, lbl in EDGE_VOICES])
    cat_opts = "".join(f'<option value="{html.escape(c)}">{html.escape(c)}</option>' for c in CATEGORIES)
    banner = f'<div class="banner">{html.escape(message)}</div>' if message else ""
    today = dt.date.today().isoformat()
    llm_badge = "LLM active (env configured)" if GEMINI_API_KEY else "Free online translator + offline pykakasi"

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Doc2Audio · Audiobook &amp; Journal Pipeline</title>
<style>
  :root {{ color-scheme:dark; --bg:#0b0f14; --card:#111827; --line:#1f2937; --fg:#f1f5f9; --mut:#94a3b8; --acc:#38bdf8; --ok:#34d399; --bad:#f87171; --warn:#fbbf24; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Inter,ui-sans-serif,system-ui,sans-serif; background:var(--bg); color:var(--fg); padding:24px 16px; }}
  .wrap {{ max-width:960px; margin:0 auto; }}
  h1 {{ font-size:22px; margin:0 0 6px; }}
  .lead {{ color:var(--mut); font-size:13px; margin:0 0 16px; }}
  .tabs {{ display:flex; gap:8px; margin-bottom:14px; flex-wrap:wrap; }}
  .tab {{ background:#0f172a; border:1px solid var(--line); color:var(--mut); padding:8px 14px; border-radius:8px; cursor:pointer; font-weight:600; font-size:13px; }}
  .tab.active {{ background:#0c2d48; border-color:var(--acc); color:var(--fg); }}
  .panel {{ display:none; }}
  .panel.active {{ display:block; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px; margin-bottom:16px; }}
  .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:12px; }}
  .grid3 {{ display:grid; grid-template-columns:1fr 1fr 1fr; gap:12px; margin-bottom:12px; }}
  @media (max-width:720px) {{ .grid,.grid3 {{ grid-template-columns:1fr; }} }}
  label {{ display:block; font-size:12px; color:var(--mut); margin-bottom:5px; }}
  input, select, textarea {{ width:100%; background:#0b1220; border:1px solid #334155; border-radius:8px; color:var(--fg); padding:8px 10px; font:inherit; font-size:13.5px; }}
  textarea {{ min-height:130px; resize:vertical; }}
  button.primary {{ background:var(--acc); color:#04121d; border:0; border-radius:8px; padding:9px 16px; font-weight:700; cursor:pointer; margin-top:10px; }}
  button.sm {{ background:#0f172a; color:var(--fg); border:1px solid #334155; border-radius:6px; padding:4px 9px; font-size:12px; cursor:pointer; margin-right:4px; }}
  button.sm.danger {{ color:var(--bad); border-color:#7f1d1d; }}
  .preview-row {{ display:flex; align-items:center; gap:10px; margin-top:6px; flex-wrap:wrap; }}
  audio {{ height:32px; max-width:280px; }}
  .banner {{ background:#0c2d48; border:1px solid #38bdf8; color:#bae6fd; padding:10px 14px; border-radius:8px; font-size:13px; margin-bottom:14px; }}
  .warn {{ background:#271e09; border:1px solid #78350f; color:#fde68a; padding:8px 12px; border-radius:8px; font-size:12px; margin:8px 0 12px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:8px 6px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ color:var(--mut); font-size:11px; text-transform:uppercase; letter-spacing:.05em; }}
  .sub {{ color:var(--mut); font-size:12px; }}
  .mono {{ font-family:ui-monospace,monospace; font-size:12px; white-space:nowrap; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:600; }}
  .pill.completed {{ background:#064e3b; color:var(--ok); }}
  .pill.running, .pill.queued {{ background:#0c4a6e; color:var(--acc); }}
  .pill.failed {{ background:#450a0a; color:var(--bad); }}
  .pill.cancelled {{ background:#334155; color:#cbd5e1; }}
  a {{ color:var(--acc); text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Doc2Audio → Audiobookshelf</h1>
  <p class="lead">Tailscale-only converter with offline Kokoro, optional fast <code>edge-tts</code>, auto chapter splitting, drop-folder ingestion, and bilingual JLPT journal audio.</p>
  {banner}
  <div class="tabs">
    <button type="button" class="tab active" onclick="showTab('docs', this)">Convert Docs</button>
    <button type="button" class="tab" onclick="showTab('journal', this)">Japanese Journal (JLPT)</button>
    <button type="button" class="tab" onclick="showTab('inbox', this)">Auto Drop-Folder</button>
  </div>

  <div id="tab-docs" class="panel active card">
    <form method="POST" action="/convert" enctype="multipart/form-data">
      <div class="grid">
        <div><label>Title</label><input name="title" placeholder="e.g. Cloud Architecture Notes" required/></div>
        <div>
          <label>Category / Folder</label>
          <select name="category" id="cat-sel" onchange="toggleCustomCat()">{cat_opts}<option value="__custom__">Custom...</option></select>
          <input name="custom_category" id="cat-custom" placeholder="Enter custom category" style="display:none;margin-top:6px;"/>
        </div>
      </div>
      <div class="grid3">
        <div>
          <label>TTS Engine</label>
          <select name="engine" id="doc-engine" onchange="populateVoices('doc-engine','doc-voice'); updatePrivacyNote();">
            <option value="kokoro">Kokoro (offline · private)</option>
            <option value="edge-tts">edge-tts (online · fast)</option>
          </select>
        </div>
        <div>
          <label>Voice</label>
          <select name="voice" id="doc-voice"></select>
        </div>
        <div>
          <label>Speed</label>
          <input name="speed" type="number" step="0.05" min="0.7" max="1.5" value="1.0"/>
        </div>
      </div>
      <div class="preview-row">
        <button type="button" class="sm" onclick="previewVoice('doc-engine','doc-voice','doc-preview')">▶ Preview voice</button>
        <audio id="doc-preview" controls style="display:none;"></audio>
        <span id="doc-privacy" class="sub">Offline local synthesis — text stays on this server.</span>
      </div>
      <div class="grid" style="margin-top:12px;">
        <div>
          <label>Split large docs into parts</label>
          <select name="split_mode">
            <option value="auto">Auto (PDF chapters or page batches)</option>
            <option value="pages">Fixed page batches</option>
            <option value="single">Single MP3</option>
          </select>
        </div>
        <div>
          <label>Pages per part (PDF)</label>
          <input name="pages_per_part" type="number" min="3" max="50" value="12"/>
        </div>
      </div>
      <div style="margin-bottom:12px;">
        <label>Upload file (.txt, .md, .pdf, .epub, .docx — max 50 MB)</label>
        <input type="file" name="file" accept=".txt,.md,.pdf,.epub,.docx"/>
      </div>
      <div>
        <label>Or paste text here (used if no file uploaded)</label>
        <textarea name="text" placeholder="Paste any article, notes, or chapter text..."></textarea>
      </div>
      <button type="submit" class="primary">Convert &amp; Publish to Audiobookshelf</button>
    </form>
  </div>

  <div id="tab-journal" class="panel card">
    <form method="POST" action="/journal" enctype="multipart/form-data">
      <div class="warn">Online translation ({html.escape(llm_badge)}) sends journal text externally. Pick <strong>Paste Japanese directly</strong> for offline-only mode.</div>
      <div class="grid3">
        <div><label>Entry Title</label><input name="title" value="{today} - Daily Entry" required/></div>
        <div><label>JLPT Target</label><select name="jlpt_level"><option>N5</option><option selected>N4</option><option>N3</option><option>N2</option><option>N1</option></select></div>
        <div><label>Category Folder</label><input name="category" value="Language Journal"/></div>
      </div>
      <div class="grid3">
        <div>
          <label>Translation Mode</label>
          <select name="mode">
            <option value="auto">Translate English → Japanese</option>
            <option value="provided-ja">Paste Japanese directly (offline)</option>
          </select>
        </div>
        <div>
          <label>TTS Engine</label>
          <select name="engine" id="j-engine" onchange="populateJournalVoices()">
            <option value="edge-tts">edge-tts (online · crisp JA)</option>
            <option value="kokoro">Kokoro (offline · private JA)</option>
          </select>
        </div>
        <div>
          <label>Japanese Voice</label>
          <select name="ja_voice" id="j-voice"></select>
        </div>
      </div>
      <div class="preview-row" style="margin-bottom:10px;">
        <input type="hidden" name="en_voice" id="j-en-voice" value="en-US-AriaNeural"/>
        <button type="button" class="sm" onclick="previewVoice('j-engine','j-voice','j-preview')">▶ Preview JA voice</button>
        <audio id="j-preview" controls style="display:none;"></audio>
        <span class="sub">Outputs 3 audio tracks (Slow 0.75x, Natural 1.0x, Bilingual Drill) + printable study sheet.</span>
      </div>
      <div>
        <label>Daily lines (10–15 lines recommended; one sentence per line — for offline mode optionally use <code>English | 日本語</code>)</label>
        <textarea name="text" placeholder="Today I woke up early and drank coffee.&#10;I reviewed five kanji before starting work." required></textarea>
      </div>
      <button type="submit" class="primary">Translate, Generate Sheet &amp; Record 3 Tracks</button>
    </form>
  </div>

  <div id="tab-inbox" class="panel card">
    <h2 style="font-size:15px;margin:0 0 8px;">Automated Drop-Folder Pipeline</h2>
    <p class="sub">Drop supported files (<code>.pdf</code>, <code>.epub</code>, <code>.docx</code>, <code>.txt</code>, <code>.md</code>) into any category subfolder inside the mounted inbox volume. Files are auto-converted after size stabilizes, published into Audiobookshelf, and moved to <code>done/</code> (or <code>failed/</code> on error).</p>
    <table>
      <thead><tr><th>Setting</th><th>Value</th></tr></thead>
      <tbody>
        <tr><td>Inbox path</td><td class="mono">{html.escape(str(INBOX_DIR))}</td></tr>
        <tr><td>Poll interval</td><td class="mono">{INBOX_POLL_SECONDS}s (2-poll stability check)</td></tr>
        <tr><td>Default engine</td><td class="mono">{html.escape(DEFAULT_INBOX_ENGINE)}</td></tr>
        <tr><td>Auto-ingested this session</td><td class="mono" id="inbox-count">{INBOX_INGESTED_COUNT}</td></tr>
        <tr><td>Category subfolders</td><td class="sub">{html.escape(", ".join(CATEGORIES))}</td></tr>
      </tbody>
    </table>
    <p class="sub" style="margin-top:10px;">Files dropped into <code>Language Journal/</code> run the bilingual journal pipeline automatically.</p>
  </div>

  <div class="card">
    <h2 style="font-size:15px;margin:0 0 10px;">Jobs <span class="sub">(persistent · auto-resumes after restart)</span></h2>
    <table>
      <thead><tr><th>Title</th><th>Status</th><th>Progress</th><th>Output / Note</th><th>Actions</th></tr></thead>
      <tbody id="jobs-body"><tr><td colspan="5" class="sub">Loading...</td></tr></tbody>
    </table>
  </div>
</div>
<script>
const KOKORO_VOICES = {kokoro_json};
const EDGE_VOICES = {edge_json};

function esc(s) {{
  return String(s ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function showTab(id, btn) {{
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-' + id).classList.add('active');
  btn.classList.add('active');
}}
function toggleCustomCat() {{
  const sel = document.getElementById('cat-sel');
  document.getElementById('cat-custom').style.display = sel.value === '__custom__' ? 'block' : 'none';
}}
function populateVoices(engId, voiceId) {{
  const eng = document.getElementById(engId).value;
  const sel = document.getElementById(voiceId);
  const list = eng === 'edge-tts' ? EDGE_VOICES : KOKORO_VOICES;
  sel.innerHTML = list.map(v => '<option value="' + esc(v.id) + '">' + esc(v.label) + '</option>').join('');
}}
function populateJournalVoices() {{
  const eng = document.getElementById('j-engine').value;
  const sel = document.getElementById('j-voice');
  const enInput = document.getElementById('j-en-voice');
  if (eng === 'edge-tts') {{
    sel.innerHTML = EDGE_VOICES.filter(v => v.id.startsWith('ja-')).map(v => '<option value="' + esc(v.id) + '">' + esc(v.label) + '</option>').join('');
    enInput.value = 'en-US-AriaNeural';
  }} else {{
    sel.innerHTML = KOKORO_VOICES.filter(v => v.id.startsWith('j')).map(v => '<option value="' + esc(v.id) + '">' + esc(v.label) + '</option>').join('');
    enInput.value = 'af_heart';
  }}
}}
function updatePrivacyNote() {{
  const eng = document.getElementById('doc-engine').value;
  const el = document.getElementById('doc-privacy');
  el.textContent = eng === 'edge-tts'
    ? 'Online synthesis — extracted text is sent over HTTPS to Microsoft Edge TTS (avoid sensitive docs).'
    : 'Offline local synthesis — text stays on this server.';
}}
function previewVoice(engId, voiceId, audioId) {{
  const eng = document.getElementById(engId).value;
  const v = document.getElementById(voiceId).value;
  const a = document.getElementById(audioId);
  a.style.display = 'inline-block';
  a.src = '/api/preview?engine=' + encodeURIComponent(eng) + '&voice=' + encodeURIComponent(v);
  a.play().catch(() => {{}});
}}
async function jobAction(id, action) {{
  await fetch('/api/jobs/' + encodeURIComponent(id) + '/' + action, {{method:'POST'}});
  refreshJobs();
}}
async function refreshJobs() {{
  try {{
    const r = await fetch('/api/jobs', {{cache:'no-store'}});
    if (!r.ok) return;
    const data = await r.json();
    const ic = document.getElementById('inbox-count');
    if (ic) ic.textContent = data.inbox_ingested ?? 0;
    const jobs = data.jobs || [];
    const tb = document.getElementById('jobs-body');
    if (!jobs.length) {{
      tb.innerHTML = '<tr><td colspan="5" class="sub">No jobs yet.</td></tr>';
      return;
    }}
    tb.innerHTML = jobs.map(j => {{
      const acts = [];
      if (j.kind === 'journal' && j.status === 'completed') acts.push('<a href="/journal/' + esc(j.id) + '"><button type="button" class="sm">Study Sheet</button></a>');
      if (j.status === 'running' || j.status === 'queued') acts.push('<button type="button" class="sm" data-id="' + esc(j.id) + '" data-action="cancel">Cancel</button>');
      if (j.status === 'failed' || j.status === 'cancelled') acts.push('<button type="button" class="sm" data-id="' + esc(j.id) + '" data-action="retry">Retry</button>');
      if (j.status !== 'running') acts.push('<button type="button" class="sm danger" data-id="' + esc(j.id) + '" data-action="delete">Delete</button>');
      const prog = (j.parts_total > 1 ? j.parts_done + '/' + j.parts_total + ' parts · ' : '') + j.done + '/' + j.total;
      return '<tr><td><strong>' + esc(j.title) + '</strong><div class="sub">' + esc(j.author) + ' · ' + esc(j.engine) + ' · ' + esc(j.voice) + (j.source === 'inbox' ? ' · inbox' : '') + '</div></td>' +
        '<td><span class="pill ' + esc(j.status) + '">' + esc(j.status) + '</span></td>' +
        '<td class="mono">' + prog + '</td>' +
        '<td class="sub">' + esc(j.output || j.error || 'in progress...') + '</td>' +
        '<td style="white-space:nowrap;">' + acts.join('') + '</td></tr>';
    }}).join('');
    tb.querySelectorAll('button[data-action]').forEach(btn => {{
      btn.addEventListener('click', () => jobAction(btn.dataset.id, btn.dataset.action));
    }});
  }} catch (_) {{}}
}}
populateVoices('doc-engine', 'doc-voice');
populateJournalVoices();
updatePrivacyNote();
refreshJobs();
setInterval(refreshJobs, 4000);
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
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/healthz":
            self._send(200, b'{"ok":true}', "application/json")
            return
        if parsed.path == "/api/jobs":
            with JOBS_LOCK:
                items = sorted(JOBS.values(), key=lambda x: x["created"], reverse=True)[:30]
            self._send(
                200,
                json.dumps({"jobs": items, "inbox_ingested": INBOX_INGESTED_COUNT}).encode("utf-8"),
                "application/json",
            )
            return
        if parsed.path == "/api/preview":
            qs = urllib.parse.parse_qs(parsed.query)
            engine = qs.get("engine", ["kokoro"])[0]
            voice = qs.get("voice", ["af_heart"])[0]
            try:
                p = get_or_build_preview(engine, voice)
                self._send(200, p.read_bytes(), "audio/mpeg")
            except Exception as exc:
                self._send(500, str(exc).encode("utf-8"), "text/plain")
            return
        if parsed.path.startswith("/journal/"):
            jid = safe_segment(parsed.path.split("/", 2)[2], "", 16)
            code, body = render_journal_page(jid)
            self._send(code, body)
            return
        self._send(200, render_page())

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        m = re.fullmatch(r"/api/jobs/([A-Za-z0-9_-]+)/(cancel|retry|delete)", parsed.path)
        if m:
            jid, action = m.group(1), m.group(2)
            with JOBS_LOCK:
                job = JOBS.get(jid)
                if not job:
                    self._send(404, b'{"error":"not found"}', "application/json")
                    return
                if action == "cancel":
                    ev = CANCEL_EVENTS.setdefault(jid, threading.Event())
                    ev.set()
                    if job["status"] == "queued":
                        job["status"] = "cancelled"
                        job["error"] = "Cancelled"
                elif action == "retry" and job["status"] in {"failed", "cancelled"}:
                    CANCEL_EVENTS[jid] = threading.Event()
                    job["status"] = "queued"
                    job["error"] = ""
                    JOB_QUEUE.put(jid)
                elif action == "delete" and job["status"] != "running":
                    JOBS.pop(jid, None)
                    CANCEL_EVENTS.pop(jid, None)
                    shutil.rmtree(JOBS_ROOT / jid, ignore_errors=True)
            save_jobs()
            self._send(200, b'{"ok":true}', "application/json")
            return

        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0 or length > MAX_UPLOAD_BYTES:
            self._send(400, render_page("Invalid or oversized upload (max 50 MB)."))
            return
        raw_body = self.rfile.read(length)
        fields, files = parse_multipart_or_form(self.headers, raw_body)

        if parsed.path == "/journal":
            title = safe_segment(fields.get("title", ""), f"{dt.date.today().isoformat()} - Entry")
            category = safe_segment(fields.get("category", ""), "Language Journal")
            jlpt_level = fields.get("jlpt_level", "N4")
            if jlpt_level not in {"N5", "N4", "N3", "N2", "N1"}:
                jlpt_level = "N4"
            mode = "provided-ja" if fields.get("mode") == "provided-ja" else "auto"
            engine = "edge-tts" if fields.get("engine") == "edge-tts" else "kokoro"
            ja_voice = safe_segment(
                fields.get("ja_voice", ""),
                "ja-JP-NanamiNeural" if engine == "edge-tts" else "jf_alpha",
                48,
            )
            en_voice = safe_segment(
                fields.get("en_voice", ""),
                "en-US-AriaNeural" if engine == "edge-tts" else "af_heart",
                48,
            )
            text = (fields.get("text") or "").strip()
            if not text:
                self._send(400, render_page("Enter journal lines first."))
                return
            job = queue_journal_job(title, category, jlpt_level, mode, engine, ja_voice, en_voice, text)
            self._send(200, render_page(f'Queued journal "{job["title"]}" ({jlpt_level}) using {engine} / {ja_voice}.'))
            return

        if parsed.path != "/convert":
            self._send(404, b"Not found", "text/plain")
            return

        title = safe_segment(fields.get("title", ""), f"doc-{int(time.time())}")
        cat_raw = fields.get("category", "Notes")
        if cat_raw == "__custom__":
            cat_raw = fields.get("custom_category", "Notes")
        category = safe_segment(cat_raw, "Notes")
        engine = "edge-tts" if fields.get("engine") == "edge-tts" else "kokoro"
        default_v = "en-US-AriaNeural" if engine == "edge-tts" else "af_heart"
        voice = safe_segment(fields.get("voice", ""), default_v, 48)
        if engine == "edge-tts" and voice not in EDGE_VOICE_IDS:
            voice = "en-US-AriaNeural"
        try:
            speed = min(1.5, max(0.7, float(fields.get("speed", "1.0"))))
        except ValueError:
            speed = 1.0
        split_mode = fields.get("split_mode", "auto")
        if split_mode not in {"auto", "pages", "single"}:
            split_mode = "auto"
        try:
            pages_per_part = min(50, max(3, int(fields.get("pages_per_part", "12"))))
        except ValueError:
            pages_per_part = 12

        if "file" in files and files["file"][0]:
            fname, fdata = files["file"]
            try:
                parts = extract_parts(fname, fdata, split_mode=split_mode, pages_per_part=pages_per_part)
            except Exception as exc:
                self._send(400, render_page(f"Could not read file: {exc}"))
                return
        else:
            pasted = (fields.get("text") or "").strip()
            parts = extract_parts("notes.txt", pasted.encode("utf-8"), split_mode=split_mode, pages_per_part=pages_per_part) if pasted else []

        if not parts:
            self._send(400, render_page("No text found — paste text or upload a supported file."))
            return
        try:
            job = queue_document_job(title, category, engine, voice, speed, parts)
        except Exception as exc:
            self._send(400, render_page(str(exc)))
            return
        self._send(
            200,
            render_page(
                f'Queued "{job["title"]}" ({job["parts_total"]} part{"s" if job["parts_total"] > 1 else ""}, {job["total"]} chunks) into {category} via {engine}.'
            ),
        )


def main() -> None:
    AUDIOBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    JOBS_ROOT.mkdir(parents=True, exist_ok=True)
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    SILENCE_DIR.mkdir(parents=True, exist_ok=True)
    INBOX_DIR.mkdir(parents=True, exist_ok=True)

    for jid in load_jobs():
        JOB_QUEUE.put(jid)

    threading.Thread(target=worker_loop, daemon=True).start()
    threading.Thread(target=inbox_watcher_loop, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", 8090), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
