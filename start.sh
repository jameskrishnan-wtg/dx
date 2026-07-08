#!/usr/bin/env bash
# Simple startup script for the DX transformer on Linux.
# Usage: ./start.sh

set -euo pipefail

# Move to the directory this script lives in (project root).
cd "$(dirname "$0")"

# Configurable host/port (override with env vars if needed).
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8090}"

# Create the virtual environment on first run.
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

# Activate the virtual environment.
source .venv/bin/activate

# Install/refresh dependencies.
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Start the transformer.
# --reload is for development; remove it for production.
echo "Starting DX on ${HOST}:${PORT}..."
exec uvicorn app.main:app --host "${HOST}" --port "${PORT}" --reload
