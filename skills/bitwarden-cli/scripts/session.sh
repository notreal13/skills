#!/usr/bin/env bash
set +x
set -euo pipefail

idle_seconds=${1:-600}
if [[ ! "$idle_seconds" =~ ^[1-9][0-9]*$ || $# -gt 1 ]]; then
  printf '%s\n' 'Usage: session.sh [idle-timeout-seconds]' >&2
  exit 2
fi
if ! command -v bw >/dev/null || ! command -v jq >/dev/null; then
  printf '%s\n' 'Bitwarden CLI and jq are required.' >&2
  exit 1
fi

unset BW_SESSION
umask 077
session_dir=$(mktemp -d "${TMPDIR:-/tmp}/bw-agent.XXXXXXXX")
unlocked=0

check_status() {
  bw status 2>/dev/null | jq -e --arg expected "$1" '.status == $expected' >/dev/null 2>&1
}

cleanup() {
  local result=$?
  trap - EXIT
  if (( unlocked )); then
    if ! bw lock >/dev/null 2>&1; then
      printf '%s\n' 'LOCK_FAILED' >&2
      result=1
    fi
    unset BW_SESSION
    if check_status locked; then
      printf '%s\n' 'LOCKED'
    else
      printf '%s\n' 'LOCK_NOT_CONFIRMED' >&2
      result=1
    fi
  fi
  rm -r -- "$session_dir"
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

mkfifo -m 600 "$session_dir/session.fifo" "$session_dir/jobs.fifo"
exec 3<> "$session_dir/session.fifo"
exec 4<> "$session_dir/jobs.fifo"
printf 'SESSION_DIR %s\n' "$session_dir"
if ! IFS= read -r -t "$idle_seconds" -u 3 BW_SESSION; then
  printf '%s\n' 'UNLOCK_TIMEOUT' >&2
  exit 1
fi
exec 3>&-
rm -- "$session_dir/session.fifo"
export BW_SESSION
if ! check_status unlocked; then
  printf '%s\n' 'UNLOCK_NOT_CONFIRMED' >&2
  exit 1
fi
unlocked=1
printf '%s\n' 'UNLOCKED'

while IFS= read -r -t "$idle_seconds" -u 4 job; do
  case "$job" in
    finish) exit 0 ;;
    status)
      if check_status unlocked; then
        printf '%s\n' 'UNLOCKED'
      else
        printf '%s\n' 'SESSION_UNAVAILABLE'
      fi
      continue ;;
  esac
  if [[ ! "$job" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*\.sh$ ||
        ! -f "$session_dir/$job" || -L "$session_dir/$job" ]]; then
    printf '%s\n' 'INVALID_JOB' >&2
    continue
  fi
  if ! bw sync >/dev/null 2>&1; then
    printf 'JOB_SYNC_FAILED %s\n' "$job" >&2
    continue
  fi
  status=0
  "$BASH" "$session_dir/$job" </dev/null 4>&- || status=$?
  printf 'JOB_EXIT %s %s\n' "$job" "$status"
done
printf '%s\n' 'IDLE_TIMEOUT'
