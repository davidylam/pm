#!/usr/bin/env bash
# Stop and remove the app container
set -euo pipefail

if [ -n "$(docker ps -aq --filter 'name=^pm-mvp$')" ]; then
  docker rm -f pm-mvp >/dev/null
  echo "Stopped pm-mvp"
else
  echo "pm-mvp is not running"
fi
