$ErrorActionPreference = "Stop"

param(
    [switch]$WithVlm,
    [switch]$SkipServe
)

$ChatModel = if ($env:CHAT_MODEL) { $env:CHAT_MODEL } else { "qwen2.5:7b" }
$EmbedModel = if ($env:EMBED_MODEL) { $env:EMBED_MODEL } else { "nomic-embed-text" }
$VlmModel = if ($env:VLM_MODEL) { $env:VLM_MODEL } else { "minicpm-v:8b" }

function Write-Log {
    param([string]$Message)
    Write-Host "[models] $Message"
}

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    throw "Ollama is not installed. Install it from https://ollama.com/download/windows"
}

try {
    ollama list | Out-Null
} catch {
    if ($SkipServe) {
        throw "Ollama is not reachable and -SkipServe was set."
    }
    Write-Log "Starting ollama serve in the background."
    Start-Process -WindowStyle Hidden -FilePath "ollama" -ArgumentList "serve"
    Start-Sleep -Seconds 3
}

Write-Log "Pulling chat model: $ChatModel"
ollama pull $ChatModel

Write-Log "Pulling embedding model: $EmbedModel"
ollama pull $EmbedModel

if ($WithVlm) {
    Write-Log "Pulling VLM model: $VlmModel"
    ollama pull $VlmModel
}

Write-Log "Installed models:"
ollama list
