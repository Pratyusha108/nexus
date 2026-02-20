# NEXUS Deployment Guide

This guide covers all supported deployment methods for NEXUS, from local Docker setups
to cloud GPU instances.

---

## Docker Deployment (Recommended)

Docker Compose bundles all required services and handles networking, volumes, and GPU passthrough.

### Quick Start

```bash
git clone https://github.com/your-org/nexus.git
cd nexus
docker compose up -d
```

### Services

| Service     | Port  | Description                                       |
|-------------|-------|---------------------------------------------------|
| Ollama      | 11434 | Local LLM inference engine                        |
| SearXNG     | 8888  | Privacy-respecting meta-search engine             |
| ChromaDB    | 8000  | Vector database for research memory               |
| Open WebUI  | 3000  | Web interface for interacting with NEXUS          |

### GPU Setup (NVIDIA)

Install the NVIDIA Container Toolkit for GPU acceleration:

```bash
sudo apt-get install -y nvidia-container-toolkit
sudo systemctl restart docker
```

The `docker-compose.yml` includes the NVIDIA runtime configuration:

```yaml
ollama:
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: all
            capabilities: [gpu]
```

### Pulling Models

```bash
docker exec -it nexus-ollama ollama pull deepseek-r1:14b
docker exec -it nexus-ollama ollama pull nomic-embed-text
```

### Port Configuration

Override default ports with a `.env` file:

```env
OLLAMA_PORT=11434
SEARXNG_PORT=8888
CHROMADB_PORT=8000
WEBUI_PORT=3000
```

### Volume Mounts

```yaml
volumes:
  ollama_data:     # Model weights and Ollama configuration
  chromadb_data:   # Vector embeddings and collection data
  searxng_config:  # SearXNG settings and engine configuration
```

---

## pip Install

```bash
python -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows
pip install -e .
```

Ollama, SearXNG, and ChromaDB must be run separately. If you encounter dependency issues:

```bash
pip install -r requirements.txt
```

---

## From Source

```bash
git clone https://github.com/your-org/nexus.git
cd nexus
make install
```

Development commands:

```bash
make dev          # Install with development dependencies
make test         # Run the test suite
make lint         # Run linters and formatters
```

---

## Cloud Deployment

### RunPod (GPU Cloud)

1. Launch a GPU pod (A40, A100, or H100 recommended).
2. Select the `runpod/pytorch` template or a custom Docker image.
3. SSH into the pod and deploy:

```bash
git clone https://github.com/your-org/nexus.git && cd nexus
docker compose up -d
```

Expose ports 3000 and 8888 through RunPod's proxy settings for remote access.

### Vast.ai

1. Search for instances with 16GB+ VRAM.
2. Select a Docker image or use SSH access.
3. Deploy with Docker Compose or pip install.

### General Cloud Guidance

- Use a GPU instance (AWS `g5.xlarge`, GCP `a2-highgpu-1g`, Azure `NC6s_v3`).
- Install Docker and the NVIDIA Container Toolkit.
- Open firewall ports for externally accessible services.
- Use a reverse proxy (nginx, Caddy) with TLS for production.

---

## Multi-GPU Setup

### Ollama Multi-GPU Configuration

```bash
export CUDA_VISIBLE_DEVICES=0,1,2,3
```

### Model Splitting Across GPUs

Ollama automatically shards large models across available GPUs. Set `OLLAMA_NUM_GPU=99`
to use maximum GPU layers. Monitor with `nvidia-smi` to verify utilization.

---

## SearXNG Configuration

### Engine Selection

Edit `searxng/settings.yml` to enable or disable search engines. Key engines for research
include `google`, `duckduckgo`, and `google_scholar`. Set `disabled: false` for each engine
you want active.

### Rate Limiting

Configure outgoing request limits in `settings.yml` under the `outgoing` key:
`request_timeout`, `max_request_timeout`, `pool_connections`, and `pool_maxsize`.

### Custom settings.yml

Mount a custom configuration by adding a volume in `docker-compose.override.yml`:

```yaml
searxng:
  volumes:
    - ./searxng/settings.yml:/etc/searxng/settings.yml:ro
```

---

## Ollama Configuration

### Model Selection Guide

| Model               | VRAM  | Speed   | Quality | Best For                |
|----------------------|-------|---------|---------|-------------------------|
| deepseek-r1:7b      | 6 GB  | Fast    | Good    | Quick research, testing |
| deepseek-r1:14b     | 12 GB | Medium  | Better  | General research        |
| deepseek-r1:32b     | 24 GB | Slower  | Best    | Deep analysis           |
| llama3.1:8b         | 6 GB  | Fast    | Good    | Alternative model       |
| nomic-embed-text    | 1 GB  | Fast    | N/A     | Embeddings (required)   |

### Context Length Settings

Create a Modelfile to customize context length, then build with `ollama create`:

```bash
# Modelfile
FROM deepseek-r1:14b
PARAMETER num_ctx 32768
```

### GPU Layers and Model Management

```bash
OLLAMA_NUM_GPU=35   # Layers on GPU (model-dependent, higher = more GPU usage)
ollama pull deepseek-r1:14b      # Primary reasoning model
ollama pull nomic-embed-text      # Embedding model (required)
```

---

## Environment Variables

| Variable                    | Default                  | Description                            |
|-----------------------------|--------------------------|----------------------------------------|
| `NEXUS_OLLAMA_URL`         | `http://localhost:11434` | Ollama API endpoint                    |
| `NEXUS_SEARXNG_URL`        | `http://localhost:8888`  | SearXNG API endpoint                   |
| `NEXUS_CHROMADB_URL`       | `http://localhost:8000`  | ChromaDB API endpoint                  |
| `NEXUS_MODEL`              | `deepseek-r1:14b`       | Primary LLM model                      |
| `NEXUS_EMBED_MODEL`        | `nomic-embed-text`      | Embedding model                        |
| `NEXUS_MAX_SEARCH_RESULTS` | `20`                     | Max search results per query           |
| `NEXUS_MAX_ITERATIONS`     | `5`                      | Max research refinement iterations     |
| `NEXUS_REPORT_FORMAT`      | `markdown`               | Output format (markdown, html, pdf)    |
| `NEXUS_LOG_LEVEL`          | `INFO`                   | Logging verbosity                      |
| `NEXUS_DATA_DIR`           | `~/.nexus`               | Local data and config directory        |

### Override Patterns

```bash
export NEXUS_MODEL=deepseek-r1:32b
export NEXUS_MAX_ITERATIONS=10
```

Or use a `.env` file in the project root.

---

## Troubleshooting

### Ollama Connection Issues

**Symptom**: `Connection refused` errors.

- Verify Ollama is running: `docker ps | grep ollama` or `ollama list`.
- Ensure `NEXUS_OLLAMA_URL` matches the actual Ollama address.
- Inside Docker, use `http://host.docker.internal:11434` instead of `localhost`.

### SearXNG Not Returning Results

**Symptom**: Empty results or timeout errors.

- Test directly: `curl http://localhost:8888/search?q=test&format=json`.
- Check `searxng/settings.yml` for disabled engines.
- Enable additional backup engines if some are rate-limited.

### ChromaDB Permission Errors

**Symptom**: `PermissionError` on writes.

- Check volume mount permissions.
- Set `user: "1000:1000"` in the docker-compose service if needed.

### Out of VRAM

**Symptom**: OOM errors when loading a model.

- Use a smaller model variant (32b -> 14b -> 7b).
- Reduce GPU layers: `OLLAMA_NUM_GPU=20`.
- Close other GPU-consuming applications.
- Check VRAM with `nvidia-smi` before starting.

### Slow Research

**Symptom**: Token generation is very slow.

- Switch to a model that fits entirely in VRAM.
- Check `ollama ps` for CPU offloading indicators.
- Update GPU drivers for optimal performance.

### Docker Networking Issues

**Symptom**: Services cannot communicate within Docker Compose.

- Ensure all services share the same Docker network.
- Use service names (`ollama`, `searxng`) as hostnames, not `localhost`.
- Restart the stack: `docker compose down && docker compose up -d`.
- Inspect: `docker network inspect nexus_default`.
