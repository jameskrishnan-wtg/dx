#!/usr/bin/env bash
# Stop script for the DX transformer on Linux.
# Kills whatever process is listening on the configured port.
# Usage: ./stop.sh   (or PORT=9000 ./stop.sh to target another port)

set -euo pipefail

# Port to stop (defaults to 8090, matching start.sh).
PORT="${PORT:-8090}"

echo "Stopping DX on port ${PORT}..."

# Discover the PID(s) listening on the port, trying common tools in turn.
PIDS=""
if command -v lsof >/dev/null 2>&1; then
  PIDS=$(lsof -ti "tcp:${PORT}" -s TCP:LISTEN 2>/dev/null || true)
elif command -v fuser >/dev/null 2>&1; then
  PIDS=$(fuser "${PORT}/tcp" 2>/dev/null || true)
elif command -v ss >/dev/null 2>&1; then
  PIDS=$(ss -ltnp "sport = :${PORT}" 2>/dev/null | grep -oP 'pid=\K[0-9]+' || true)
fi

# Nothing found: report and exit cleanly.
if [ -z "${PIDS}" ]; then
  echo "No process found listening on port ${PORT}."
  exit 0
fi

# Terminate the process(es).
echo "Killing PID(s): ${PIDS}"
kill ${PIDS} 2>/dev/null || true
echo "Stopped."
