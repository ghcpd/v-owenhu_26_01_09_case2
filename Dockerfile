FROM python:3.11-slim

WORKDIR /app

# Copy application files
COPY input.py .
COPY input_backup.py .
COPY new_version.py .
COPY auto_test.py .
COPY run_test.sh .
COPY requirements.txt .

# Install dependencies
RUN apt-get update && apt-get install -y imagemagick gzip && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt

# Create logs directory
RUN mkdir -p logs

# Set execution permissions
RUN chmod +x run_test.sh

# Default command
CMD ["/bin/bash"]
