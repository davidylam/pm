#!/usr/bin/env bash
# Build the image and start the app container on http://localhost:8000
set -euo pipefail

cd "$(dirname "$0")/.."
NAME=pm-mvp
PORT=8000

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running. Start Docker and try again." >&2
  exit 1
fi

mkdir -p data
docker rm -f "$NAME" >/dev/null 2>&1 || true
docker build -t "$NAME" .
ENV_ARGS=()
if [ -f .env ]; then ENV_ARGS=(--env-file .env); fi
docker run -d --name "$NAME" -p "$PORT:8000" -v "$PWD/data:/app/data" ${ENV_ARGS[@]+"${ENV_ARGS[@]}"} "$NAME" >/dev/null

for _ in $(seq 1 30); do
  if curl -fsS "http://localhost:$PORT/api/hello" >/dev/null 2>&1; then
    echo "Running at http://localhost:$PORT"
    exit 0
  fi
  sleep 1
done

echo "Server did not become healthy. Logs:" >&2
docker logs "$NAME" >&2
exit 1
