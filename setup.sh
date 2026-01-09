#!/usr/bin/env bash
set -e
python3 -m pip install --user -r requirements.txt || true
chmod +x run_test.sh auto_test.py

echo "Setup complete"
