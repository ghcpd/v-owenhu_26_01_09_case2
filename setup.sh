#!/usr/bin/env bash
set -euo pipefail
python -m pip install --upgrade pip
if [ -f requirements.txt ]; then
  pip install --no-cache-dir -r requirements.txt || true
fi
python auto_test.py
