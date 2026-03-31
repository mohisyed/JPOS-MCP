FROM python:3.11-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Dependencies first — Docker layer caching
COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev

# Application code
COPY main.py .
COPY servers/ ./servers/
COPY core/ ./core/
COPY data/ ./data/
COPY knowledge/ ./knowledge/

# Pre-download embedding model at build time — avoids 30-60s cold start delay
RUN uv run python -c \
    "from sentence_transformers import SentenceTransformer; \
     SentenceTransformer('all-MiniLM-L6-v2')"

# Pre-ingest docs if present in build context
RUN [ -f knowledge/sources/proguide.pdf ] && \
    uv run python knowledge/ingest.py || \
    echo "No docs in build context — ingest manually after startup"

# Security: never run as root
RUN useradd -m -u 1001 appuser && chown -R appuser /app
USER appuser

HEALTHCHECK --interval=30s --timeout=10s --retries=3 --start-period=90s \
    CMD curl -sf http://localhost:8000/health || exit 1

EXPOSE 8000
ENV MCP_TRANSPORT=http MCP_PORT=8000 LOG_LEVEL=INFO PYTHONUNBUFFERED=1

CMD ["uv", "run", "python", "main.py"]
