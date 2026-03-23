#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"

cd "${ROOT_DIR}"

if [[ ! -d .venv ]]; then
  printf '.venv not found. Run bash scripts/setup-recommended.sh first.\n' >&2
  exit 1
fi

exec .venv/bin/uvicorn local_doc_qa.webapp:app --host "${HOST}" --port "${PORT}"
