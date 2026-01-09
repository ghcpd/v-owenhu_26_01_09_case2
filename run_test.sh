#!/usr/bin/env bash
set -e
mkdir -p logs
python3 auto_test.py
exit_code=$?
if [ $exit_code -eq 0 ]; then
  echo "$(date -u +'%Y-%m-%d %H:%M:%S') TEST PASSED" >> logs/test_run.log
else
  echo "$(date -u +'%Y-%m-%d %H:%M:%S') TEST FAILED" >> logs/test_run.log
fi
exit $exit_code
