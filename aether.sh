#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$root/.venv/bin/python" ]]; then echo "Run bash ./install.sh first" >&2; exit 3; fi
exec "$root/.venv/bin/python" -m aetherfluid "$@"
