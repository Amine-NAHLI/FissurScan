#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "=== FissurScan : Generation / Verification des donnees fictives (C12, F5) ==="
echo "Dossier projet : $PROJECT_ROOT"

PY_CMD=""
for cand in "$PROJECT_ROOT/.venv/bin/python" "$PROJECT_ROOT/venv/bin/python" "python3" "python"; do
    if command -v "$cand" >/dev/null 2>&1; then
        if "$cand" -c "import sys; assert sys.version_info >= (3, 8)" >/dev/null 2>&1; then
            PY_CMD="$cand"
            break
        fi
    fi
done

if [ -z "$PY_CMD" ]; then
    echo "[ERREUR] Python 3.8+ introuvable sur ce systeme." >&2
    exit 1
fi

PYTHONUTF8=1 "$PY_CMD" "$SCRIPT_DIR/build_fictif_data.py" "$@"
