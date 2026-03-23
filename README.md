# local-doc-qa

Local PDF and image question answering over Ollama.

This project is optimized for a single-user local workflow:

- `PDF -> text extraction / OCR -> RAG -> qwen2.5`
- `Image -> multimodal model`

It runs fully on-device and is tuned for laptop-class machines, especially the `24GB RAM` range where a `7B` text model is still practical but OCR and VLM should remain optional.

## Features

- Local-first PDF QA with Ollama
- Automatic routing between text-layer PDF and OCR PDF
- Chroma persistent vector store
- OCR fallback with `pdf2image + PaddleOCR`
- Optional direct image QA with `minicpm-v`
- Local UI with CLI fallback, suitable for GitHub distribution

## Recommended Setup

For the recommended `24GB RAM` profile:

- Chat model: `qwen2.5:7b`
- Embedding model: `nomic-embed-text`
- Vector store: `Chroma`
- OCR: optional
- VLM: optional

Current defaults are conservative:

- `CHUNK_SIZE=700`
- `CHUNK_OVERLAP=100`
- `TOP_K=3`

These values reduce context size and help keep retrieval stable on smaller machines.

## Quick Start

### macOS

```bash
git clone <your-repo-url>
cd ocr
bash scripts/setup-recommended.sh
bash scripts/run-ui.sh
```

Then open:

```text
http://127.0.0.1:8000
```

If port `8000` is already in use:

```bash
PORT=8765 bash scripts/run-ui.sh
```

Then open:

```text
http://127.0.0.1:8765
```

If you need OCR support:

```bash
bash scripts/setup-recommended.sh --ocr
```

If you need OCR and image QA:

```bash
bash scripts/setup-recommended.sh --ocr --with-vlm
```

### Windows

Install Ollama first:

- https://ollama.com/download/windows

Then from PowerShell:

```powershell
git clone <your-repo-url>
cd ocr
powershell -ExecutionPolicy Bypass -File scripts/setup-recommended.ps1
powershell -ExecutionPolicy Bypass -File scripts/run-ui.ps1
```

Then open:

```text
http://127.0.0.1:8000
```

If port `8000` is already in use:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run-ui.ps1 -Port 8765
```

If you need OCR support:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup-recommended.ps1 -Ocr
```

If you need OCR and image QA:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup-recommended.ps1 -Ocr -WithVlm
```

## Local UI

The UI is the recommended entry point for most users. Start it with:

```bash
bash scripts/run-ui.sh
```

Then open:

```text
http://127.0.0.1:8000
```

If `8000` is occupied:

```bash
PORT=8765 bash scripts/run-ui.sh
```

The UI lets you:

- upload PDF and image files directly from the browser
- choose a whole folder from the browser on supported browsers
- drag and drop files into the page
- specify a folder path on your machine
- index all supported files in that folder
- skip files that were already indexed by file hash
- browse indexed documents
- select a document and ask questions

## Usage

If you prefer the CLI, activate the virtual environment first:

```bash
source .venv/bin/activate
```

Check environment health:

```bash
local-doc-qa doctor
```

Index a PDF:

```bash
local-doc-qa ingest ~/Documents/report.pdf
```

Index all supported files in a folder:

```bash
local-doc-qa ingest-dir ~/Documents/my-pdfs
```

Index a folder and force OCR for PDFs:

```bash
local-doc-qa ingest-dir ~/Documents/scans --force-ocr
```

Force OCR for a scanned PDF:

```bash
local-doc-qa ingest ~/Documents/scan.pdf --force-ocr
```

Ask one question:

```bash
local-doc-qa ask <doc_id> "這份文件的重點是什麼？"
```

Interactive chat:

```bash
local-doc-qa chat <doc_id>
```

Ask an image directly with the configured VLM:

```bash
local-doc-qa ask-image ~/Documents/chart.jpg "這張圖表的趨勢是什麼？"
```

## How It Works

Text-layer PDF:

```text
PDF -> pypdf -> chunk -> Ollama embeddings -> Chroma -> qwen2.5
```

Scanned PDF:

```text
PDF -> pdf2image -> PaddleOCR -> chunk -> Ollama embeddings -> Chroma -> qwen2.5
```

Image QA:

```text
Image -> minicpm-v
```

The app first tries text extraction. If the extracted text is too sparse, it falls back to OCR automatically.
Folder ingestion scans for:

- `.pdf`
- `.jpg`
- `.jpeg`
- `.png`
- `.bmp`
- `.webp`

## Scripts

`scripts/setup-recommended.sh`

- Recommended entry point
- Installs the default text RAG stack
- OCR and VLM are opt-in
- After this step, you can start the UI directly with `bash scripts/run-ui.sh`

```bash
bash scripts/setup-recommended.sh
bash scripts/setup-recommended.sh --ocr
bash scripts/setup-recommended.sh --ocr --with-vlm
```

`scripts/setup-recommended.ps1`

- Recommended Windows entry point
- Installs the default text RAG stack
- OCR and VLM are opt-in

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup-recommended.ps1
powershell -ExecutionPolicy Bypass -File scripts/setup-recommended.ps1 -Ocr
powershell -ExecutionPolicy Bypass -File scripts/setup-recommended.ps1 -Ocr -WithVlm
```

`scripts/bootstrap-macos.sh`

- Creates `.venv`
- Installs dependencies
- Can install OCR dependencies

`scripts/bootstrap-windows.ps1`

- Creates `.venv`
- Installs dependencies on Windows
- Can install OCR extras
- Requires Poppler separately if you want scanned PDF OCR

`scripts/setup-models.sh`

- Pulls Ollama models
- Can optionally pull the VLM

`scripts/setup-models.ps1`

- Pulls Ollama models on Windows
- Can optionally pull the VLM

`scripts/run-chat.sh`

- Loads `.venv`
- Forwards arguments to the CLI

`scripts/run-ui.sh`

- Starts the localhost web UI
- Default address: `http://127.0.0.1:8000`
- Can override port, for example `PORT=8765 bash scripts/run-ui.sh`

`scripts/run-ui.ps1`

- Starts the localhost web UI on Windows
- Default address: `http://127.0.0.1:8000`
- Can override port, for example `powershell -ExecutionPolicy Bypass -File scripts/run-ui.ps1 -Port 8765`

## macOS Notes

Install Ollama:

- https://ollama.com/download/mac

Install Poppler if you need scanned PDF OCR:

```bash
brew install poppler
```

If you install OCR manually, you need both:

```bash
pip install paddlepaddle==3.3.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
pip install -e .[ocr]
```

## Windows Notes

Recommended Python:

- Python `3.11`

Recommended Ollama install:

- https://ollama.com/download/windows

If you need scanned PDF OCR on Windows, install Poppler and make sure `pdftoppm` is on `PATH`.

One common approach is:

1. Download a Windows Poppler build.
2. Add its `Library\bin` directory to your `PATH`.
3. Open a new PowerShell window and verify:

```powershell
pdftoppm -h
```

If you install OCR manually in Windows, use:

```powershell
.venv\Scripts\python.exe -m pip install -e ".[ocr]"
```

## Project Structure

```text
src/local_doc_qa/
  main.py
  service.py
  config.py
  llm/ollama_client.py
  loaders/pdf_loader.py
  loaders/ocr_loader.py
  rag/splitter.py
  rag/vector_store.py

scripts/
  setup-recommended.sh
  setup-recommended.ps1
  bootstrap-macos.sh
  bootstrap-windows.ps1
  setup-models.sh
  setup-models.ps1
  run-chat.sh
  run-ui.sh
  run-ui.ps1
```

## Current Status

This repo has been validated against:

- text-layer PDF ingestion
- OCR ingestion with `pdf2image + PaddleOCR`
- local Ollama chat + embeddings
- Chroma vector backend

A sample quality comparison report is available at [receipt-2894-7880-quality-report.md](/Users/wenhsu/Documents/wenyen/ocr/reports/receipt-2894-7880-quality-report.md#L1).

## Limitations

- Best suited for small to medium document sets
- OCR is slower than text extraction
- VLM is intentionally not part of the default path
- Very large scanned PDFs will still benefit from page caching and incremental indexing

## License

MIT. See [LICENSE](/Users/wenhsu/Documents/wenyen/ocr/LICENSE).
