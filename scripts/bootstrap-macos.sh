#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3.11}"
INSTALL_OCR=0
FORCE_RECREATE_VENV=0

usage() {
  cat <<'EOF'
Usage:
  bash scripts/bootstrap-macos.sh [options]

Options:
  --ocr              Install OCR dependencies and Poppler. Skip this for the recommended 24GB profile.
  --python BIN       Python binary to use for the virtualenv. Default: python3.11
  --force            Recreate .venv even if it already exists.
  -h, --help         Show this help message.

Examples:
  bash scripts/bootstrap-macos.sh
  bash scripts/bootstrap-macos.sh --ocr
  bash scripts/setup-recommended.sh
  PYTHON_BIN=/opt/homebrew/bin/python3.11 bash scripts/bootstrap-macos.sh --ocr
EOF
}

log() {
  printf '[bootstrap] %s\n' "$1"
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    printf 'Missing command: %s\n' "$1" >&2
    exit 1
  fi
}

while (($# > 0)); do
  case "$1" in
    --ocr)
      INSTALL_OCR=1
      shift
      ;;
    --python)
      PYTHON_BIN="${2:-}"
      if [[ -z "${PYTHON_BIN}" ]]; then
        printf '--python requires a value\n' >&2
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

if ! command -v brew >/dev/null 2>&1; then
  printf 'Homebrew is required on macOS. Install it from https://brew.sh/\n' >&2
  exit 1
fi

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  log "Python binary ${PYTHON_BIN} not found. Installing python@3.11 via Homebrew."
  brew install python@3.11
fi

if [[ "${INSTALL_OCR}" -eq 1 ]]; then
  log "Installing Poppler for pdf2image."
  brew install poppler
fi

if [[ "${FORCE_RECREATE_VENV}" -eq 1 && -d .venv ]]; then
  log "Removing existing .venv."
  rm -rf .venv
fi

if [[ ! -d .venv ]]; then
  log "Creating virtual environment with ${PYTHON_BIN}."
  "${PYTHON_BIN}" -m venv .venv
fi

require_cmd .venv/bin/python

log "Upgrading pip toolchain."
.venv/bin/python -m pip install -U pip setuptools wheel

if [[ "${INSTALL_OCR}" -eq 1 ]]; then
  log "Installing PaddlePaddle runtime required by PaddleOCR."
  .venv/bin/python -m pip install paddlepaddle==3.3.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
  log "Installing project with OCR extras."
  .venv/bin/python -m pip install -e '.[ocr]'
else
  log "Installing project."
  .venv/bin/python -m pip install -e .
fi

if [[ ! -f .env ]]; then
  log "Creating .env from .env.example."
  cp .env.example .env
fi

log "Running basic CLI doctor check."
.venv/bin/local-doc-qa doctor || true

cat <<'EOF'

Bootstrap complete.

Next steps:
  1. source .venv/bin/activate
  2. bash scripts/setup-models.sh
  3. local-doc-qa doctor

EOF
