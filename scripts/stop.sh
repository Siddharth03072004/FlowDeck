#!/usr/bin/env bash
set -eu

container_name="${CONTAINER_NAME:-pm-app}"
docker stop "$container_name"
