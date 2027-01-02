# Audiobookshelf + Doc2Audio Stack

Self-hosted audiobook server and document-to-audio converter running on an ARM64 cloud VM with decoupled block storage.

## Overview
- **`audiobookshelf`:** Audiobook/podcast server fronted over Tailscale and a DMZ reverse proxy.
- **`kokoro`:** Internal offline neural TTS service (no public port).
- **`doc2audio`:** Tailscale-only web UI and background worker supporting:
  - Document conversion (`.txt`, `.md`, `.pdf`, `.epub`, `.docx`, or pasted text) into chaptered `.mp3` parts under `/audiobooks/<Category>/<Title>/`.
  - Dual TTS engine selector: offline **Kokoro** (for private documents) and optional online **`edge-tts`** (faster synthesis, sends text externally).
  - Browser voice preview, PDF boilerplate cleanup, persistent chunk caching with retry/resume, and job controls (cancel/retry/delete).
  - Optional drop-folder auto-ingestion under `/inbox/<Category>/` (defaults to offline Kokoro; moves processed files to `done/` or `failed/`).
  - Optional bilingual study journal mode generating written reading/token notes alongside slow, natural, and bilingual drill audio tracks.

## Optional `.env` Variables (never commit)
All integrations below are optional and disabled when unset:
- `GEMINI_API_KEY` — optional LLM upgrade for level-tuned translation, vocabulary, and grammar notes.
- `ABS_URL`, `ABS_API_TOKEN`, `ABS_LIBRARY_ID` — optional library scan trigger after each published part.
- `DEFAULT_INBOX_ENGINE` — `kokoro` (default, offline) or `edge-tts`.

## Access
- Converter UI: Tailscale-only on port `8090`.
- Audiobookshelf: Tailscale-only on port `13378`, or via the configured DMZ reverse-proxy hostname.
