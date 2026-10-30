#!/bin/bash
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT" || exit 1
if [ -x "$ROOT/.venv/bin/python" ]; then PY="$ROOT/.venv/bin/python"; else PY="${PYTHON:-python3}"; fi
sudo -E "$PY" scripts/chroot/patch_config.py
code=$?
echo "exit=$code"; read -n 1 -s -r -p "Press any key to close..."
