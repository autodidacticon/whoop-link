# Multi-stage Dockerfile for Wellness Pledge API

FROM python:3.12-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set working directory
WORKDIR /app


FROM base AS builder

# Copy local dependency packages first (needed for path-based deps)
COPY whoop-client /deps/whoop-client

# Copy dependency files (exclude uv.lock to avoid baked-in local paths)
COPY api/pyproject.toml ./

# Rewrite the local path source to point to /deps inside the container
RUN sed -i 's|path = "../whoop-client"|path = "/deps/whoop-client"|g' pyproject.toml

# Create virtual environment and install dependencies
RUN uv venv /app/.venv --python $(which python3) && \
    VIRTUAL_ENV=/app/.venv uv pip install /deps/whoop-client && \
    VIRTUAL_ENV=/app/.venv uv pip install .


FROM base AS runtime

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY api/ /app/

# Remove files not needed at runtime
RUN rm -rf /app/tests /app/htmlcov /app/coverage.json /app/__pycache__ \
    /app/docker-compose.yml /app/pytest.ini /app/.coveragerc /app/.coverage

# Set environment to use virtual environment
ENV PATH="/app/.venv/bin:$PATH"

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/v1/health')"

# Run the application
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
