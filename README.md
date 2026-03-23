# local-doc-qa

本機 PDF / 圖片問答 CLI，推理與 embedding 都走本地 Ollama。

目前提供兩條路徑：

- `PDF / 圖片 -> 文字抽取 / OCR -> RAG -> qwen2.5`
- `圖片 -> 多模態模型直接問答`

`PDF` 若是掃描件，會先轉頁面圖片再 OCR。  
`RAG` 存的是抽出的文字與 metadata，不是原始 JPG。

## 1. 你會用到哪些模型

最低建議先下載兩個：

- `qwen2.5:7b`
- `nomic-embed-text`

如果你要直接對圖片問答，再加：

- `minicpm-v:8b`

## 2. 從 Ollama 安裝開始

以下以 macOS 為主。

### Step 1: 安裝 Ollama

1. 到官方下載頁安裝 macOS 版  
   https://ollama.com/download/mac
2. 安裝完成後開新終端機，確認版本：

```bash
ollama --version
```

3. 確認 Ollama 服務可用：

```bash
ollama list
```

如果服務沒有啟動，可以執行：

```bash
ollama serve
```

官方文件：

- macOS: https://docs.ollama.com/macos
- API: https://docs.ollama.com/api

### Step 2: 下載模型

先抓文字模型與 embedding 模型：

```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

如果你要圖片問答，再抓視覺模型：

```bash
ollama pull minicpm-v:8b
```

官方模型頁：

- https://ollama.com/library/qwen2.5
- https://ollama.com/library/nomic-embed-text
- https://ollama.com/library/minicpm-v

### Step 3: 快速手動測試

```bash
ollama run qwen2.5:7b
```

輸入一段中文問題，確認模型能正常回應。

## 3. 安裝這個專案

建議使用 Python 3.10 以上。

### GitHub 快速開始

如果你要讓別人 clone 後直接開始，用這組最短：

```bash
git clone <your-repo-url>
cd ocr
bash scripts/bootstrap-macos.sh --ocr
bash scripts/setup-models.sh --with-vlm
source .venv/bin/activate
local-doc-qa doctor
```

如果只想先跑文字 PDF RAG，不裝 OCR 與 VLM：

```bash
git clone <your-repo-url>
cd ocr
bash scripts/bootstrap-macos.sh
bash scripts/setup-models.sh
source .venv/bin/activate
local-doc-qa doctor
```

### 基本安裝

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
```

如果你要啟用 OCR：

```bash
pip install -e .[ocr]
```

把環境變數檔複製一份：

```bash
cp .env.example .env
```

預設 `.env`：

```env
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CHAT_MODEL=qwen2.5:7b
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_VLM_MODEL=minicpm-v:8b
```

## 4. OCR / 掃描 PDF 額外需求

如果你要處理掃描 PDF 或圖片 OCR，除了 Python 套件外，還需要系統依賴。

### Step 4.1: 確認 Homebrew

如果你還沒裝 Homebrew，先安裝：

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

安裝完成後確認：

```bash
brew --version
```

### Step 4.2: 安裝 Poppler

`pdf2image` 需要 `Poppler`，否則掃描 PDF 不能轉頁面圖片。

你需要讓 `pdftoppm` 可在 PATH 找到。  
macOS 最直接的方式是：

```bash
brew install poppler
```

安裝後檢查：

```bash
which pdftoppm
pdftoppm -h | head -n 1
```

### Step 4.3: 安裝 OCR 依賴

先啟用虛擬環境，再安裝含 OCR 的專案依賴：

```bash
source .venv/bin/activate
pip install -U pip setuptools wheel
pip install -e .[ocr]
```

如果 `paddleocr` 安裝過程卡住，先確認你使用的是 Python 3.10 到 3.12。  
`Python 3.13` 對部分科學計算與 OCR 依賴相容性通常比較差，不建議當第一選擇。

你可以這樣建立 Python 3.11 環境：

```bash
brew install python@3.11
/opt/homebrew/bin/python3.11 -m venv .venv
source .venv/bin/activate
python --version
pip install -U pip setuptools wheel
pip install -e .[ocr]
```

### Step 4.4: OCR 安裝後驗證

先確認 CLI 與 Ollama 正常：

```bash
local-doc-qa doctor
```

再用一張中文圖片測試 OCR 流程：

```bash
local-doc-qa ingest ~/Documents/page1.jpg
```

如果這一步成功，代表：

- `PaddleOCR` 可正常初始化
- 圖片可正常讀取
- embedding 模型與 Ollama API 可正常工作

安裝說明與其他平台：

- https://pdf2image.readthedocs.io/en/latest/installation.html

如果沒裝 Poppler，純文字 PDF 還是可以正常用；只有掃描 PDF 轉圖會失敗。

### Step 4.5: 常見錯誤

`Error: PaddleOCR is not installed`

- 代表你只安裝了基本版依賴
- 解法：`pip install -e .[ocr]`

`Poppler was not found`

- 代表 `pdftoppm` 不在 PATH
- 解法：`brew install poppler`
- 安裝後用 `which pdftoppm` 確認

`Ollama is not reachable`

- 代表本機 `11434` 沒有服務
- 解法：先執行 `ollama serve`

`No text could be extracted from the document`

- 可能是 PDF 沒文字層，也可能 OCR 沒成功
- 解法：改用 `--force-ocr`，例如：

```bash
local-doc-qa ingest ~/Documents/scan.pdf --force-ocr
```

`pip install -e .[ocr]` 失敗

- 優先確認 Python 版本，不要先用 3.13
- 建議切到 Python 3.11 後重建 `.venv`

## 5. 指令用法

### 檢查環境

```bash
local-doc-qa doctor
```

會檢查 Ollama 是否可連，以及本機已下載哪些模型。

### 建立索引

純文字 PDF：

```bash
local-doc-qa ingest ~/Documents/report.pdf
```

掃描 PDF 強制 OCR：

```bash
local-doc-qa ingest ~/Documents/scan.pdf --force-ocr
```

圖片 OCR 建索引：

```bash
local-doc-qa ingest ~/Documents/page1.jpg
```

### 列出文件 ID

```bash
local-doc-qa list-docs
```

### 問單題

```bash
local-doc-qa ask report-abc12345 "這份文件的重點是什麼？"
```

### 進入對話模式

```bash
local-doc-qa chat report-abc12345
```

### 直接用多模態模型問圖片

```bash
local-doc-qa ask-image ~/Documents/chart.jpg "這張圖表的趨勢是什麼？"
```

## 6. RAG 是怎麼做的

### 純文字 PDF

```text
PDF -> pypdf 抽文字 -> chunk -> Ollama embedding -> 本地 JSON index -> 檢索 -> qwen2.5 回答
```

### 掃描 PDF

```text
PDF -> pdf2image 轉每頁 JPG -> PaddleOCR 抽文字 -> chunk -> embedding -> 檢索 -> qwen2.5 回答
```

### 圖片直問

```text
JPG / PNG -> minicpm-v -> 直接回答
```

也就是說：

- `pdf2image` 是給掃描 PDF 或要把 PDF 頁面送進 VLM 時用的
- `RAG` 處理的是文字內容與頁碼 metadata
- 多模態模型主要用來補看圖表、版面與 OCR 不穩的頁面

## 7. 專案結構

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
```

## 8. 目前限制

- 向量索引目前是本地 JSON，先求簡單可用，之後可換成 Chroma 或 FAISS。
- OCR 目前依賴 `PaddleOCR`。
- `ask-image` 只支援圖片，不直接支援原生 PDF；若你要讓 VLM 看 PDF 頁面，先把 PDF 轉頁面圖片。
- 尚未做 Web UI。

## 9. Scripts

專案內建三個腳本：

`scripts/bootstrap-macos.sh`

- 建立 `.venv`
- 安裝 Python 套件
- 可選擇安裝 OCR 依賴
- 自動建立 `.env`

```bash
bash scripts/bootstrap-macos.sh --ocr
```

`scripts/setup-models.sh`

- 檢查 Ollama
- 拉 chat / embedding 模型
- 可選擇一併拉 VLM

```bash
bash scripts/setup-models.sh --with-vlm
```

`scripts/run-chat.sh`

- 自動載入 `.venv`
- 直接轉發到 CLI

```bash
bash scripts/run-chat.sh doctor
bash scripts/run-chat.sh ingest ~/Documents/report.pdf
```

## 10. 下一步建議

你可以先照這個順序驗證：

1. `bash scripts/bootstrap-macos.sh --ocr`
2. `bash scripts/setup-models.sh --with-vlm`
3. `source .venv/bin/activate`
4. `local-doc-qa doctor`
5. `local-doc-qa ingest your.pdf`
6. `local-doc-qa ask <doc_id> "你的問題"`

如果你之後要我繼續，我下一步會建議補：

- Chroma / FAISS 持久化
- OCR 結果快取
- Web UI
- PDF 頁面級 VLM 補強
