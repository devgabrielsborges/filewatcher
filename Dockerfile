# Python-based image for File Watcher
FROM python:3.13-slim

# Install system dependencies (curl for API calls)
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv package manager
RUN pip install uv

WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install Python dependencies
RUN uv sync --frozen

# Copy application code
COPY src/ ./src/

# Create watched folder directory
RUN mkdir -p watchedfolder

# Set Python path
ENV PYTHONPATH=/app

# Command to run the file watcher
CMD ["uv", "run", "python", "src/main.py", "media_watcher_config.json"]
