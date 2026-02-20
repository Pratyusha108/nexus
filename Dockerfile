FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .
RUN pip install --no-cache-dir -e .

# Create data directories
RUN mkdir -p /app/data/knowledge_base /app/output /app/nexus_sessions

ENV NEXUS_CONFIG_PATH=/app/configs/nexus_config.yaml
ENV NEXUS_DATA_DIR=/app/data

ENTRYPOINT ["nexus"]
CMD ["--help"]
