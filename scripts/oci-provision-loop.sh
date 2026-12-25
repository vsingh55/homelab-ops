#!/usr/bin/env bash
# ==============================================================================
# OCI Always-Free Declarative Provisioning Retry Wrapper
# Keeps Terraform HCL pure/declarative and retries strictly on transient
# "Out of host capacity" errors with jittered exponential-ish backoff (60-300s).
# Exits immediately on success or any non-capacity error (auth/syntax/quota).
# ==============================================================================
set -euo pipefail

TF_DIR="${TF_DIR:-infrastructure/oci}"
MAX_ATTEMPTS="${MAX_ATTEMPTS:-120}"
MIN_SLEEP="${MIN_SLEEP:-60}"
MAX_SLEEP="${MAX_SLEEP:-300}"
LOG_FILE="${LOG_FILE:-/tmp/oci-provision-loop.log}"

if ! command -v terraform >/dev/null 2>&1; then
  echo "[ERROR] terraform not found in PATH" >&2
  exit 1
fi

log() {
  printf '[%s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "$LOG_FILE"
}

notify_discord() {
  local msg="$1"
  if [[ -n "${DISCORD_WEBHOOK_URL:-}" ]]; then
    curl -sS -X POST -H "Content-Type: application/json" \
      -d "{\"content\":\"${msg}\"}" "$DISCORD_WEBHOOK_URL" >/dev/null || true
  fi
}

log "Initializing Terraform in ${TF_DIR} (max_attempts=${MAX_ATTEMPTS})"
terraform -chdir="$TF_DIR" init -input=false -no-color >>"$LOG_FILE" 2>&1
terraform -chdir="$TF_DIR" validate -no-color >>"$LOG_FILE" 2>&1

attempt=1
while (( attempt <= MAX_ATTEMPTS )); do
  log "Attempt ${attempt}/${MAX_ATTEMPTS}: running terraform apply"
  tmp_out=$(mktemp /tmp/oci-apply-XXXXXX.log)
  set +e
  terraform -chdir="$TF_DIR" apply -auto-approve -input=false -no-color >"$tmp_out" 2>&1
  rc=$?
  set -e

  cat "$tmp_out" >>"$LOG_FILE"

  if (( rc == 0 )); then
    log "SUCCESS: Full OCI Always-Free allocation provisioned with zero errors!"
    grep -E '^(core_a1|witness|data_obs|uptime_kuma)' "$tmp_out" || true
    notify_discord "✅ OCI Always-Free provisioning completed on attempt ${attempt}."
    rm -f "$tmp_out"
    exit 0
  fi

  if grep -qiE "Out of host capacity|OutOfCapacity|InsufficientCapacity|InternalError.*capacity" "$tmp_out"; then
    base=$(( MIN_SLEEP + (attempt - 1) * 30 ))
    (( base > MAX_SLEEP )) && base=$MAX_SLEEP
    jitter=$(( RANDOM % 31 ))
    sleep_for=$(( base + jitter ))
    (( sleep_for > MAX_SLEEP )) && sleep_for=$MAX_SLEEP
    log "Capacity shortage detected (attempt ${attempt}). Retrying in ${sleep_for}s..."
    rm -f "$tmp_out"
    sleep "$sleep_for"
    attempt=$(( attempt + 1 ))
    continue
  fi

  log "FATAL: Non-capacity Terraform error detected — stopping immediately (never retry auth/syntax/quota errors)."
  tail -n 40 "$tmp_out"
  notify_discord "❌ OCI provisioning failed with a non-capacity error on attempt ${attempt}. Check ${LOG_FILE}."
  rm -f "$tmp_out"
  exit "$rc"
done

log "STOPPED: Reached MAX_ATTEMPTS=${MAX_ATTEMPTS} without full capacity."
exit 2
