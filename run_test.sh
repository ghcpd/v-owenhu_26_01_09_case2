#!/usr/bin/env bash
set -euo pipefail
WD=$(cd "$(dirname "$0")" && pwd)
LOGDIR="$WD/logs"
mkdir -p "$LOGDIR"
LOG="$LOGDIR/test_run.log"
: > "$LOG"
python -u "$WD/test_runner.py" --target "$WD/input_backup.py" --workdir "$WD" 2>&1 | tee -a "$LOG"
python -u "$WD/test_runner.py" --target "$WD/input.py" --workdir "$WD" 2>&1 | tee -a "$LOG"
# propagate exit code of patched run (the test_runner will exit non-zero if patched fails)
EXIT_CODE=${PIPESTATUS[0]}
if [ $EXIT_CODE -ne 0 ]; then
  echo "$(date '+%Y-%m-%d %H:%M:%S') | run_test.sh | FINAL | TEST FAILED" | tee -a "$LOG"
  exit $EXIT_CODE
fi
echo "$(date '+%Y-%m-%d %H:%M:%S') | run_test.sh | FINAL | TEST PASSED" | tee -a "$LOG"
exit 0
