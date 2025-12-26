FROM python:3.11-slim

LABEL maintainer="Deployment Approval Requester"
LABEL version="1.0.0"

# Install git (needed for GitHub CLI and actions)
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY main.py .

# Make main script executable
RUN chmod +x main.py

# Set entrypoint
ENTRYPOINT ["python", "main.py"]

