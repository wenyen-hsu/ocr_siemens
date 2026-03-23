#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WITH_OCR=0
WITH_VLM=0
FORCE_RECREATE_VENV=0
PYTHON_BIN="${PYTHON_BIN:-python3.11}"

usage() {
  cat <<'EOF'
Usage:
  bash scripts/setup-recommended.sh [options]

Recommended profile:
  - qwen2.5:7b
  - nomic-embed-text
  - Chroma vector store
  - No OCR unless explicitly enabled
  - No VLM unless explicitly enabled

Options:
  --ocr              Also install OCR dependencies.
  --with-vlm         Also pull the VLM model.
  --python BIN       Python binary to use for the virtualenv. Default: python3.11
  --force            Recreate .venv before installing.
  -h, --help         Show this help message.
EOF
}

while (($# > 0)); do
  case "$1" in
    --ocr)
      WITH_OCR=1
      shift
      ;;
    --with-vlm)
      WITH_VLM=1
      shift
      ;;
    --python)
      PYTHON_BIN="${2:-}"
      if [[ -z "${PYTHON_BIN}" ]]; then
        printf -- '--python requires a value\n' >&2
        exit 1
      fi
      shift 2
      ;;
    --force)
      FORCE_RECREATE_VENV=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      printf 'Unknown option: %s\n' "$1" >&2
      usage
      exit 1
      ;;
  esac
done

cd "${ROOT_DIR}"

bootstrap_args=()
if [[ "${WITH_OCR}" -eq 1 ]]; then
  bootstrap_args+=(--ocr)
fi
if [[ "${FORCE_RECREATE_VENV}" -eq 1 ]]; then
  bootstrap_args+=(--force)
fi

PYTHON_BIN="${PYTHON_BIN}" bash scripts/bootstrap-macos.sh "${bootstrap_args[@]}"

model_args=()
if [[ "${WITH_VLM}" -eq 1 ]]; then
  model_args+=(--with-vlm)
fi

bash scripts/setup-models.sh "${model_args[@]}"

cat <<'EOF'

Recommended setup complete.

Next steps:
  1. bash scripts/run-ui.sh
  2. Open http://127.0.0.1:8000
  3. If port 8000 is busy, run: PORT=8765 bash scripts/run-ui.sh
  4. If you prefer CLI, run: source .venv/bin/activate

EOF
