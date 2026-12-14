#!/usr/bin/env bash
set -euo pipefail

UPSTREAM_DIR="${MODELXRAY_UPSTREAM_DIR:-$HOME/upstream/ModelXRay-a880e33}"
EXPECTED_COMMIT="a880e332f556fc71faf8d3753931005d5d019339"
EXPECTED_REMOTE="https://github.com/danigil/ModelXRay.git"

if [ ! -d "$UPSTREAM_DIR/.git" ]; then
  echo "ERROR: upstream checkout not found: $UPSTREAM_DIR" >&2
  exit 1
fi

ROOT="$(git -C "$UPSTREAM_DIR" rev-parse --show-toplevel)"
REMOTE="$(git -C "$UPSTREAM_DIR" remote get-url origin)"
ACTUAL_COMMIT="$(git -C "$UPSTREAM_DIR" rev-parse HEAD)"
BRANCH="$(git -C "$UPSTREAM_DIR" symbolic-ref --short -q HEAD || echo DETACHED)"
STATUS="$(git -C "$UPSTREAM_DIR" status --porcelain)"

printf 'Upstream path: %s\n' "$ROOT"
printf 'Origin: %s\n' "$REMOTE"
printf 'HEAD: %s\n' "$ACTUAL_COMMIT"
printf 'Branch: %s\n' "$BRANCH"

if [ "$REMOTE" != "$EXPECTED_REMOTE" ]; then
  echo "ERROR: unexpected origin URL" >&2
  exit 1
fi
if [ "$ACTUAL_COMMIT" != "$EXPECTED_COMMIT" ]; then
  echo "ERROR: upstream HEAD does not match the pinned commit" >&2
  exit 1
fi
if [ -n "$STATUS" ]; then
  echo "ERROR: upstream worktree is not clean:" >&2
  printf '%s\n' "$STATUS" >&2
  exit 1
fi
if ! grep -qi "Attribution-NonCommercial-NoDerivatives 4.0 International" "$UPSTREAM_DIR/LICENSE"; then
  echo "ERROR: expected CC BY-NC-ND 4.0 marker not found in LICENSE" >&2
  exit 1
fi

echo "OK: pinned Model X-Ray checkout, declared license marker, clean worktree."
