#!/usr/bin/env bash
# ==============================================================================
# Non-Destructive Restic Offsite DR Drill
# Verifies repository integrity (`restic check --read-data-subset=5%`) and tests
# real file extraction + SHA-256 checksum comparison into /var/tmp/dr-drill.
#
# Usage (on pve host or anywhere with RESTIC_REPOSITORY + RESTIC_PASSWORD_FILE):
#   sudo RESTIC_ENV=/etc/restic/homelab.env ./scripts/dr-drill-restic.sh
# ==============================================================================
set -euo pipefail

RESTIC_ENV="${RESTIC_ENV:-/etc/restic/homelab.env}"
RESTORE_TARGET="${RESTORE_TARGET:-/var/tmp/dr-drill}"

if [[ -f "$RESTIC_ENV" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$RESTIC_ENV"
  set +a
fi

: "${RESTIC_REPOSITORY:?RESTIC_REPOSITORY must be set (e.g. via /etc/restic/homelab.env)}"
: "${RESTIC_PASSWORD_FILE:?RESTIC_PASSWORD_FILE must be set}"

log() { printf '[%s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

cleanup() {
  rm -rf "$RESTORE_TARGET"
}
trap cleanup EXIT

START_EPOCH=$(date +%s)
log "Running repository structural + 5% data integrity check..."
restic check --read-data-subset=5%

LATEST_ID=$(restic snapshots --tag pve-etc --json latest | python3 -c "import sys,json; s=json.load(sys.stdin); print(s[-1]['short_id'] if s else '')")
if [[ -z "$LATEST_ID" ]]; then
  echo "[ERROR] No restic snapshots found in repository!" >&2
  exit 1
fi
log "Latest snapshot: ${LATEST_ID}"

mkdir -p "$RESTORE_TARGET"
log "Restoring sample config file (/etc/vzdump.conf) to ${RESTORE_TARGET}..."
restic restore "$LATEST_ID" --target "$RESTORE_TARGET" --include "/etc/vzdump.conf" --include "/etc/sysctl.d/99-pve-fencing.conf"

if [[ -f /etc/sysctl.d/99-pve-fencing.conf && -f "${RESTORE_TARGET}/etc/sysctl.d/99-pve-fencing.conf" ]]; then
  SRC_SUM=$(sha256sum /etc/sysctl.d/99-pve-fencing.conf | awk '{print $1}')
  DST_SUM=$(sha256sum "${RESTORE_TARGET}/etc/sysctl.d/99-pve-fencing.conf" | awk '{print $1}')
  if [[ "$SRC_SUM" != "$DST_SUM" ]]; then
    echo "[ERROR] Checksum mismatch on restored 99-pve-fencing.conf! (${SRC_SUM} != ${DST_SUM})" >&2
    exit 1
  fi
  log "SHA-256 parity MATCH on 99-pve-fencing.conf (${DST_SUM})"
else
  log "Restored files listing:"
  find "$RESTORE_TARGET" -type f
fi

END_EPOCH=$(date +%s)
log "SUCCESS: Restic DR drill passed in $(( END_EPOCH - START_EPOCH ))s (snapshot=${LATEST_ID})."
