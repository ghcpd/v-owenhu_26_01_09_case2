#!/bin/bash
# Setup script for Linux/macOS environments

echo "Setting up environment for File Processing Security Patch Testing"
echo "=================================================================="

# Check Python availability
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed. Please install Python 3.7+"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies from requirements.txt..."
pip install --upgrade pip
pip install -r requirements.txt

# Create logs directory
if [ ! -d "logs" ]; then
    mkdir -p logs
    echo "Created logs directory"
fi

# Make test scripts executable
chmod +x run_test.sh
chmod +x auto_test.py

echo "=================================================================="
echo "Setup complete!"
echo "To activate the environment, run: source venv/bin/activate"
echo "To run tests, execute: python3 auto_test.py"
echo "To check logs, run: tail -f logs/test_run.log"
