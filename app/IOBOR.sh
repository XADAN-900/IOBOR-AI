#!/usr/bin/env bash
# Linux / macOS: ./IOBOR.sh
set -e
cd "$(dirname "$0")"
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

PY=""
for v in python3.12 python3.11 python3.13 python3.10 python3; do
    if command -v "$v" >/dev/null 2>&1; then
        if "$v" -c "import sys; sys.exit(0 if (3,10)<=sys.version_info[:2]<=(3,13) else 1)" 2>/dev/null; then
            PY="$v"
            break
        fi
    fi
done
[ -z "$PY" ] && PY=$(command -v python3 || true)
[ -z "$PY" ] && { echo "Python 3.10-3.13 kur."; exit 1; }

if [ -x .venv/bin/python ] && .venv/bin/python -m pip --version >/dev/null 2>&1; then
    :
else
    rm -rf .venv
    if ! "$PY" -m venv .venv; then
        echo "Ortam olusturulamadi. Ubuntu/Debian'da: sudo apt install python3-venv"
        exit 1
    fi
fi

exec .venv/bin/python iobor.py "$@"
