# Multi-stage build for production-ready RAG application
FROM python:3.11-slim as builder

# Set build environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install Python dependencies
COPY app/requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Production stage
FROM python:3.11-slim as production

# Set production environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app"

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user for security
RUN groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Create application directory and set ownership
RUN mkdir -p /app && chown -R appuser:appgroup /app
WORKDIR /app

# Copy application files with proper ownership
COPY --chown=appuser:appgroup app/ .

# Create directory for logs and temporary files
RUN mkdir -p /app/logs /app/tmp && \
    chown -R appuser:appgroup /app/logs /app/tmp

# Switch to non-root user
USER appuser

# Expose application port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default environment variables (can be overridden)
ENV FAQ_DIR=faqs \
    LLM_MODEL=gpt-3.5-turbo \
    EMBED_MODEL=text-embedding-ada-002 \
    CHUNK_SIZE=200 \
    TOP_K_DEFAULT=4 \
    DD_SERVICE=rag-k8s-demo \
    DD_ENV=production

# Set up graceful shutdown handling
STOPSIGNAL SIGTERM

# Run the application
CMD ["python", "run_server.py"]

# Labels for metadata
LABEL org.opencontainers.image.title="RAG Kubernetes Demo" \
      org.opencontainers.image.description="Production-ready RAG system with Datadog LLM observability" \
      org.opencontainers.image.vendor="Datadog" \
      org.opencontainers.image.source="https://github.com/DataDog/rag-k8s-demo" \
      org.opencontainers.image.version="1.0.0" \
      maintainer="datadog-team"
