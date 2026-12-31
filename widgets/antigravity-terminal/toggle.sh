#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$HOME/.cache/antigravity-terminal.pid"

if [[ -f "$PID_FILE" ]] && kill -0 "$(<"$PID_FILE")" 2>/dev/null; then
  kill "$(<"$PID_FILE")" 2>/dev/null || true
  rm -f "$PID_FILE"
else
  nohup "$SCRIPT_DIR/run.sh" >/dev/null 2>&1 &
fi
