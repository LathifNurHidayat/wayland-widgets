#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

LAYER_SHELL_SO=""
for candidate in \
  /usr/lib64/libgtk-layer-shell.so.0 \
  /usr/lib/libgtk-layer-shell.so.0 \
  /usr/lib/x86_64-linux-gnu/libgtk-layer-shell.so.0 \
  /usr/lib/aarch64-linux-gnu/libgtk-layer-shell.so.0 \
  /usr/local/lib/libgtk-layer-shell.so.0; do
  if [[ -f "$candidate" ]]; then
    LAYER_SHELL_SO="$candidate"
    break
  fi
done

if [[ -n "$LAYER_SHELL_SO" ]]; then
  exec env LD_PRELOAD="$LAYER_SHELL_SO" python3 "$SCRIPT_DIR/widget.py" "$@"
else
  exec python3 "$SCRIPT_DIR/widget.py" "$@"
fi
