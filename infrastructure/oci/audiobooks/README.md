# Audiobookshelf + Kokoro TTS (`oci-core-a1`)

Runs 24/7 on Oracle Cloud Mumbai (`oci-core-a1`, ARM64, decoupled `50 GB` `/mnt/oci-data` volume) so text/document-to-audio conversion and roaming playback keep working even when the home Mini PC is offline.

## Components
- **`audiobookshelf` (`100.116.25.12:13378`):** Tailscale-only backend; public `https://audio.vijaysingh.cloud` enters via `oci-uptime-kuma` DMZ Caddy + Fail2Ban (DNS-only grey cloud, no Cloudflare proxy or Access SSO).
- **`kokoro` (`kokoro:8880`):** Offline ARM64 neural TTS (`Kokoro-FastAPI`), internal Docker network only (`cpus: 1.5`, `mem_limit: 3g`).
- **`doc2audio` (`100.116.25.12:8090`):** Tailscale-only web uploader (`.txt`, `.md`, `.pdf`, `.epub`, `.docx`, or pasted text) → chunks text → synthesizes via Kokoro → muxes ID3/duration metadata with `ffmpeg` → saves straight into `/mnt/oci-data/audiobooks/library/<Author>/<Title>/<Title>.mp3`.

## Access
- **Convert docs (Tailscale required):** `http://100.116.25.12:8090`
- **Audiobookshelf admin/mobile:** `http://100.116.25.12:13378` (Tailscale) or `https://audio.vijaysingh.cloud` (after adding the grey-cloud `A` record → `155.248.243.123`).
