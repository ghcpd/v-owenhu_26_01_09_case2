#!/bin/bash

# Setup script for Linux/macOS
echo "Setting up environment..."

# Install Python if not present (Ubuntu/Debian example)
if ! command -v python3 &> /dev/null; then
    echo "Installing Python3..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-pip
fi

# Install requirements
pip3 install -r requirements.txt

echo "Setup complete."