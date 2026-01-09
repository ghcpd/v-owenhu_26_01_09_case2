#!/bin/bash
# Linux/macOS test runner script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$SCRIPT_DIR/logs/test_run.log"

# Ensure logs directory exists
mkdir -p "$SCRIPT_DIR/logs"

# Create timestamp
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# Run tests
echo "Starting test execution at $TIMESTAMP" >> "$LOG_FILE"
echo "========================================" >> "$LOG_FILE"

cd "$SCRIPT_DIR"

# Run vulnerability tests
echo "[$TIMESTAMP] Running vulnerability tests..." >> "$LOG_FILE"
python3 auto_test.py >> "$LOG_FILE" 2>&1
TEST_RESULT=$?

echo "========================================" >> "$LOG_FILE"
END_TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
echo "Test execution completed at $END_TIMESTAMP" >> "$LOG_FILE"

if [ $TEST_RESULT -eq 0 ]; then
    echo "TEST PASSED" >> "$LOG_FILE"
    exit 0
else
    echo "TEST FAILED" >> "$LOG_FILE"
    exit 1
fi
