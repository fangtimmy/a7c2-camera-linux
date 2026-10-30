#!/bin/bash
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT" || exit 1
if [ -x "$ROOT/.venv/bin/python" ]; then PY="$ROOT/.venv/bin/python"; else PY="${PYTHON:-python3}"; fi
sudo -E "$PY" scripts/chroot/hold_start.py xtest_chroot
code=$?
chown -R "${SUDO_UID:-$(id -u)}:${SUDO_GID:-$(id -g)}" results 2>/dev/null || true
echo "exit=$code"; read -n 1 -s -r -p "Press any key to close..."
