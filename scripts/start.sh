#!/usr/bin/env bash
set -eu

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
container_name="${CONTAINER_NAME:-pm-app}"
image_name="${IMAGE_NAME:-pm-app}"
port="${PORT:-8000}"

cd "$project_root"

if [ ! -f .env ]; then
  echo "Missing .env. Copy .env.example to .env and configure it first." >&2
  exit 1
fi

if docker container inspect "$container_name" >/dev/null 2>&1; then
  if [ "$(docker inspect --format '{{.State.Running}}' "$container_name")" = "true" ]; then
    echo "Application is already running at http://localhost:$port"
    exit 0
  fi

  docker rm "$container_name"
fi

docker build -t "$image_name" .
docker run --detach --name "$container_name" --env-file .env -p "$port:8000" "$image_name"
echo "Application is starting at http://localhost:$port"
