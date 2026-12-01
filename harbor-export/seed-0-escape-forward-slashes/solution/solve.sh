#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_ROOT="${WORKSPACE_ROOT:-/workspace}"
SOLUTION_DIR="${SOLUTION_DIR:-/solution}"
cd "$WORKSPACE_ROOT"
git apply --check "$SOLUTION_DIR/reference.patch"
git apply "$SOLUTION_DIR/reference.patch"
