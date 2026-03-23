#!/usr/bin/env bash

set -euo pipefail

CHAT_MODEL="${CHAT_MODEL:-qwen2.5:7b}"
EMBED_MODEL="${EMBED_MODEL:-nomic-embed-text}"
VLM_MODEL="${VLM_MODEL:-minicpm-v:8b}"
INSTALL_VLM=0
SKIP_SERVE=0

usage() {
  cat <<'EOF'
Usage:
  bash scripts/setup-models.sh [options]

Options:
  --with-vlm         Also pull the configured VLM model. Skip this for the recommended 24GB profile.
  --skip-serve       Do not auto-start Ollama in the background if it is not running.
  -h, --help         Show this help message.

Environment overrides:
  CHAT_MODEL=qwen2.5:7b
  EMBED_MODEL=nomic-embed-text
  VLM_MODEL=minicpm-v:8b

Examples:
  bash scripts/setup-models.sh
  bash scripts/setup-models.sh --with-vlm
EOF
}

log() {
  printf '[models] %s\n' "$1"
}

while (($# > 0)); do
  case "$1" in
    --with-vlm)
      INSTALL_VLM=1
      shift
      ;;
    --skip-serve)
      SKIP_SERVE=1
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

if ! command -v ollama >/dev/null 2>&1; then
  printf 'Ollama is not installed. Install it from https://ollama.com/download/mac\n' >&2
  exit 1
fi

if ! ollama list >/dev/null 2>&1; then
  if [[ "${SKIP_SERVE}" -eq 1 ]]; then
    printf 'Ollama is not reachable and --skip-serve was set.\n' >&2
    exit 1
  fi
  log "Starting ollama serve in the background."
  nohup ollama serve >/tmp/local-doc-qa-ollama.log 2>&1 &
  sleep 3
fi

log "Pulling chat model: ${CHAT_MODEL}"
ollama pull "${CHAT_MODEL}"

log "Pulling embedding model: ${EMBED_MODEL}"
ollama pull "${EMBED_MODEL}"

if [[ "${INSTALL_VLM}" -eq 1 ]]; then
  log "Pulling VLM model: ${VLM_MODEL}"
  ollama pull "${VLM_MODEL}"
fi

log "Installed models:"
ollama list
