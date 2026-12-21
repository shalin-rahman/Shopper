#!/usr/bin/env bash
# Copies the API and the migrations to a temp dir so the demo never touches the repo.
set -euo pipefail
src="$(cd "$(dirname "$0")/../.." && pwd)"
dst="$(mktemp -d)"
mkdir -p "$dst/apps"
cp -r "$src/apps/api" "$dst/apps/api"
cp -r "$src/database" "$dst/database"
find "$dst" -name __pycache__ -type d -prune -exec rm -rf {} +
echo "$dst/apps/api"
