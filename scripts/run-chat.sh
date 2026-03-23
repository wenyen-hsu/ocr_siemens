#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ ! -d "${ROOT_DIR}/.venv" ]]; then
  printf '.venv not found. Run bash scripts/setup-recommended.sh first.\n' >&2
  exit 1
fi

source "${ROOT_DIR}/.venv/bin/activate"
exec local-doc-qa "$@"
