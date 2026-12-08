#!/usr/bin/env bash
# Project launcher — sets Oracle Instant Client on LD_LIBRARY_PATH so that
# python-oracledb can initialise in thick mode (required for NNE encryption).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ORACLE_LIB="$HOME/oracle-instant/usr/lib/oracle/23/client64/lib"

# Prepend only if the directory exists and is not already present
if [[ -d "$ORACLE_LIB" && ":$LD_LIBRARY_PATH:" != *":$ORACLE_LIB:"* ]]; then
    export LD_LIBRARY_PATH="$ORACLE_LIB:${LD_LIBRARY_PATH:-}"
fi

# Activate the virtual environment if not already active
if [[ -z "${VIRTUAL_ENV:-}" && -f "$SCRIPT_DIR/.venv/bin/activate" ]]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
fi

exec python "$SCRIPT_DIR/main.py" "$@"
