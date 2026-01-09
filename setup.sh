#!/usr/bin/env bash
set -e
python -m venv .venv
# shellcheck disable=SC1091
. .venv/bin/activate
pip install -r requirements.txt || true
chmod +x run_test.sh || true
