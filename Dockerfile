# -------------------------------------------
# STAGE 1: The Builder (Compiling & Setup)
# -------------------------------------------
FROM python:3.10-slim AS builder

WORKDIR /app

# Install system build dependencies (if any C-extensions are needed later)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy only the dependency definitions first (Caching strategy)
COPY pyproject.toml .
COPY src/ src/

# Create a virtual environment and install the package
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install the package in editable mode (or standard mode)
RUN pip install .

# -------------------------------------------
# STAGE 2: The Runtime (Clean & Secure)
# -------------------------------------------
FROM python:3.10-slim AS runtime

WORKDIR /app

# Copy the virtual environment from the builder
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app /app

# Set environment variables
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONPATH="/app/src"
ENV PYTHONUNBUFFERED=1

# Expose the standard MCP port (if using SSE) or keep ready for Stdio
# For Stdio (Claude Desktop), we don't need EXPOSE.

# Default Entrypoint
ENTRYPOINT ["python", "src/clarifi/gateway.py"]