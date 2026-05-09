# Multi-stage Dockerfile for Wellness Pledge Evaluator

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
COPY pledge-client /deps/pledge-client

# Copy dependency files (exclude uv.lock to avoid baked-in local paths)
COPY evaluator/pyproject.toml ./

# Rewrite the local path sources to point to /deps inside the container
RUN sed -i 's|path = "../whoop-client"|path = "/deps/whoop-client"|g' pyproject.toml && \
    sed -i 's|path = "../pledge-client"|path = "/deps/pledge-client"|g' pyproject.toml

# Create virtual environment and install dependencies
RUN uv venv /app/.venv --python $(which python3) && \
    VIRTUAL_ENV=/app/.venv uv pip install /deps/whoop-client && \
    VIRTUAL_ENV=/app/.venv uv pip install /deps/pledge-client && \
    VIRTUAL_ENV=/app/.venv uv pip install .


FROM base AS runtime

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY evaluator/ /app/

# Remove files not needed at runtime
RUN rm -rf /app/tests /app/__pycache__ /app/docker-compose.yml

# Set environment to use virtual environment
ENV PATH="/app/.venv/bin:$PATH"

# Default entrypoint runs the worker
# Override with command to run the scheduler instead
CMD ["python", "worker.py"]
