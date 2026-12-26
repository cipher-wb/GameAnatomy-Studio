#!/usr/bin/env bash
set -euo pipefail
TARGET_ROOT="${1:-$HOME/.agents/skills}"
REPO_ROOT="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$TARGET_ROOT"

for dir in "$REPO_ROOT"/skills/*/; do
  name="$(basename "$dir")"
  rm -rf "$TARGET_ROOT/$name"
  cp -R "$dir" "$TARGET_ROOT/$name"
  echo "[OK] Installed skill '$name' -> $TARGET_ROOT/$name"
done

echo "All GameAnatomy-Studio skills installed. Pair with REA (reverse-engineer-anything) on any machine."
