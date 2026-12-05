# Space Fractions Desktop Application - Dockerfile
# Multi-stage build for a lightweight container

# Build stage
FROM python:3.11-slim AS builder

WORKDIR /app

# Copy source code
COPY . .

# Install any build dependencies (none needed for stdlib-only app)
# This stage is mainly for consistency

# Runtime stage
FROM python:3.11-slim

WORKDIR /app

# Install tkinter system dependencies (required for GUI)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tk \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Copy application code
COPY --chown=appuser:appuser . .

# Expose port (not used for desktop app, but good practice)
EXPOSE 8080

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV DISPLAY=:0

# Health check (verifies Python and imports work)
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import tkinter; import sqlite3; import game; import user; import admin; import storage; import ui; print('OK')" || exit 1

# Default command runs the application
# Note: For GUI apps in Docker, you need X11 forwarding or VNC
# For headless testing, use: python -m unittest discover -s tests -v
CMD ["python", "main.py"]

# Alternative entrypoint for testing
# ENTRYPOINT ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]