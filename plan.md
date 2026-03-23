# 本地 PDF / 圖片 QA 專案計畫書

## 1. 結論摘要

這個專案在你的目標環境上是可行的，但要用「CPU 優先、OCR 與 RAG 分層、VLM 只在必要時啟用」的策略來做。

- 可行：`i7-1365U + 32GB RAM` 足夠跑 Ollama 上的 7B 級文字模型與 8B 級視覺模型量化版。
- 代價：如果沒有 NVIDIA / AMD 獨顯，Windows 上多半會以 CPU 為主，推理速度可用但不會很快，尤其是 OCR 後大段 context 或 VLM 圖像問答。
- 建議：第一版先把「純文字 PDF + OCR 文件轉文字 + 本地 RAG CLI」做穩，再決定是否加 Web UI 與 VLM 頁面理解。

結論上，原始計畫方向正確，約 80% 可直接採用；但有幾個地方需要調整，否則 Windows 安裝、中文檢索品質與後續維護會比預期痛。

## 2. 可行性評估

### 2.1 硬體與模型

- `qwen2.5:7b` 在 Ollama library 目前仍可直接使用，模型大小約 `4.7GB`，適合做本地中文文件 QA。
- `qwen2.5vl:7b` 與 `minicpm-v:8b` 也可直接在 Ollama 使用，但它們更適合「補刀」，不適合當整條主流程預設模型。
- 你的機器若沒有 NVIDIA / AMD 顯卡，Ollama 官方 Windows 文件只明確寫到 NVIDIA 與 AMD Radeon GPU 支援；因此實務上要預期主要是 CPU 推理。

評估：

- 純文字 PDF QA：高可行。
- 掃描 PDF / JPG 經 OCR 後再 QA：高可行。
- 直接以 VLM 長時間處理多頁掃描文件：可行，但速度與資源使用不會漂亮，不建議當主路徑。

### 2.2 工程選型

- `Ollama`：適合作為本地推理層，CLI 與 HTTP API 都成熟，適合你的需求。
- `pypdf` / `pdfplumber`：適合純文字 PDF；其中 `pypdf` 官方也明確提到掃描頁面通常要改用 OCR。
- `pdf2image`：可用，但 Windows 上需要額外安裝 `Poppler`，這是原計畫必須顯式列出的依賴。
- `PaddleOCR`：中文 OCR 能力好，但安裝與依賴比 `tesseract` 重；建議作為主方案，另保留 `tesseract` 當 fallback。
- `Chroma`：適合 PoC 與單機持久化，但其 GitHub issue 上近幾個月仍有 `PersistentClient` 在持久化與資源釋放上的問題回報。第一版可以用，但要鎖版本並保留切換到 `FAISS + SQLite metadata` 的退路。

### 2.3 原計畫中建議修正的點

1. embedding 不要先走雲端或外部模型下載流程
   - 既然目標是完全本地，第一版直接用 Ollama 的 `/api/embed` 配本地 embedding model。
   - 這樣可統一模型管理、減少另一套推理依賴。

2. 不要一開始就把 VLM 納入主流程
   - 掃描 PDF 的主流程應該是 `OCR -> chunk -> retrieve -> text LLM answer`。
   - 只有在圖表、表格、版面位置、印章、簽名等 OCR 難處理的情況，才觸發 VLM。

3. PDF 解析路徑要做分流
   - 不是所有 PDF 都需要 OCR。
   - 正確作法是先做文字抽取，再依「文字量不足 / 頁面疑似掃描件」自動切到 OCR。

4. 中文檢索要先驗證 embedding 品質
   - `all-MiniLM-L6-v2` 可快速驗證流程，但對中文文件檢索不是最穩妥的選擇。
   - 第一版若要極簡，可直接採用本地 Ollama embedding；若中文召回不佳，再升級 embedding 模型。

## 3. 我的建議架構

### 3.1 推薦技術堆疊

- 語言：Python 3.11
- 套件管理：`uv` 或 `venv + pip`
- LLM 推理：Ollama
- 主文字模型：`qwen2.5:7b`
- 視覺模型：`minicpm-v:8b`，`qwen2.5vl:7b` 作為替代比較組
- PDF 文字抽取：`pypdf`
- PDF 掃描轉圖：`pdf2image`
- OCR：`PaddleOCR`
- 向量庫：`Chroma`
- Embedding：先用 Ollama local embedding API
- CLI：`typer`
- 記錄：`logging`
- 設定：`.env` + `pydantic-settings`

### 3.2 執行策略

主流程分三條：

1. 純文字 PDF
   - `pypdf` 抽文字
   - 若每頁文字量正常，直接進 RAG

2. 掃描 PDF
   - `pdf2image` 轉頁面圖片
   - `PaddleOCR` 抽文字
   - 文字進 RAG

3. 單張圖片 / OCR 困難頁
   - 預設先 OCR
   - 若使用者指定 `--use-vlm`，或偵測到是圖表 / 表格密集頁，再把圖片與問題送到 VLM

## 4. 實作分期

## 階段 0：環境確認與基準測試

目標：把本地模型與依賴跑通，先知道這台機器的真實延遲。

工作項目：

- 安裝 Ollama。
- 測試 `ollama run qwen2.5`。
- 測試 `ollama run minicpm-v`。
- 建立 Python 專案骨架。
- 確認 Windows 上 `pdf2image` 所需的 Poppler 已安裝。
- 確認 PaddleOCR 可在 CPU 模式跑通一張中文圖片。

驗收標準：

- CLI 可成功呼叫 `http://localhost:11434/api/chat`。
- OCR 對 1 張中文 JPG 能產出可讀文字。
- 可以紀錄基準：
  - 文字模型首 token 延遲
  - 1000 字 context 的回應時間
  - OCR 單頁耗時

## 階段 1：純文字 PDF 問答 CLI

目標：先把最穩、最常用的路徑做起來。

建議目錄：

```text
local_doc_qa/
  ├─ pyproject.toml
  ├─ README.md
  ├─ .env.example
  ├─ plan.md
  ├─ src/local_doc_qa/
  │  ├─ main.py
  │  ├─ config.py
  │  ├─ models.py
  │  ├─ logging_config.py
  │  ├─ loaders/
  │  │  ├─ pdf_loader.py
  │  │  └─ detect.py
  │  ├─ rag/
  │  │  ├─ splitter.py
  │  │  ├─ embedder.py
  │  │  ├─ vector_store.py
  │  │  ├─ index_registry.py
  │  │  └─ retriever.py
  │  └─ llm/
  │     └─ ollama_client.py
  ├─ data/
  │  ├─ documents/
  │  ├─ indexes/
  │  └─ cache/
  └─ tests/
```

工作項目：

- 用 `pypdf` 抽頁面文字。
- 實作 `scan-vs-text` 判斷邏輯：
  - 每頁字數
  - 全文有效字數
  - 空白比例
- 實作 chunking：
  - 建議先用 `600-900` 中文字元
  - overlap `80-120`
- 用 Ollama embedding API 建立向量。
- 用 Chroma 建 collection。
- 啟動 CLI 問答 loop。
- 回答時附上來源頁碼與片段。

驗收標準：

- `python -m local_doc_qa.main ingest <pdf>`
- `python -m local_doc_qa.main ask <doc_id> "問題"`
- `python -m local_doc_qa.main chat <doc_id>`
- 回答中能標示來源頁面。

## 階段 2：加入 OCR 與圖片問答

目標：覆蓋掃描 PDF 與 JPG/PNG。

工作項目：

- 新增 `image_loader.py`
- 新增 `ocr_service.py`
- 新增 `pdf_ocr_loader.py`
- 掃描 PDF 自動走：
  - `pdf2image`
  - `PaddleOCR`
  - page-tag 合併文字
- CLI 加上：
  - `ingest-image`
  - `--force-ocr`
  - `--use-vlm`

驗收標準：

- 一份掃描 PDF 能被索引並回答內容問題。
- 一張中文文件圖片能被 OCR 並回答內容問題。
- `--use-vlm` 能對單頁圖片做直接問答。

## 階段 3：穩定化與維運性

目標：讓這個工具可長期使用。

工作項目：

- 補 `.env` 與 config 管理
- 補 logging 與錯誤處理
- 補 smoke tests
- 文件 hash 去重
- 增量索引
- 問答輸出引文片段
- 建立 benchmark 指令
- 加入模型健康檢查：
  - `ollama ps`
  - `ollama list`

驗收標準：

- 同一份文件不重複重建索引。
- 常見錯誤有可讀訊息：
  - Poppler 不存在
  - PaddleOCR 初始化失敗
  - Ollama 未啟動
  - 模型未 pull

## 階段 4：選配升級

這階段不列入第一版必要範圍。

- FastAPI API 層
- Web UI
- 表格 / 版面結構化抽取
- 多文件集合檢索
- 問答歷史記憶
- VLM + RAG 混合頁面理解

## 5. 風險與對策

### 5.1 最大風險

1. Windows OCR / PDF 依賴安裝
   - 風險：`pdf2image` 需要 Poppler，PaddleOCR 也比一般純 Python 套件重。
   - 對策：階段 0 就單獨驗證，不要等主程式寫完才測。

2. 沒有獨顯時的推理延遲
   - 風險：VLM 與大 context QA 會慢。
   - 對策：把 VLM 改為 on-demand，預設只走 OCR + text LLM。

3. 中文檢索品質不穩
   - 風險：embedding 若選太偏英文，RAG 命中率會差。
   - 對策：先用小型本地 embedding 跑通流程，再用一組中文 PDF 基準集測召回率，必要時更換 embedding 模型。

4. Chroma 在 Windows 上的持久化穩定性
   - 風險：官方 repo issue 可見 `PersistentClient` 仍有 Windows / 資源釋放相關問題回報。
   - 對策：鎖定已驗證版本；若遇到問題，切換為 `FAISS + SQLite metadata`。

### 5.2 非必要但值得提前規劃

- 文件前處理快取
- OCR 結果快取
- 每頁圖片快取
- 單元測試與回歸樣本集

## 6. 我的版本規劃

### v0.1：純文字 PDF RAG

範圍：

- ingest PDF
- 建索引
- ask/chat
- 顯示來源頁碼

不做：

- OCR
- VLM
- Web UI

### v0.2：掃描 PDF / 圖片 OCR

範圍：

- OCR loader
- 自動分流
- OCR 快取

### v0.3：VLM 補強

範圍：

- `--use-vlm`
- 指定頁面圖像理解
- 表格 / 圖表頁面專用流程

## 7. 具體執行清單

### 第 1 天

- 建專案骨架
- 接 Ollama chat API
- 接 Ollama embed API
- 做 PDF ingest + ask

### 第 2 天

- 補 OCR
- 掃描 PDF 分流
- 加入索引快取與 logging

### 第 3 天

- 補測試與 README
- 加 `--use-vlm`
- 跑 benchmark 並調整 chunk / top-k

## 8. 建議的依賴清單

第一版建議依賴：

```txt
typer
requests
pydantic
pydantic-settings
pypdf
pdf2image
pillow
chromadb
paddleocr
python-dotenv
rich
```

說明：

- 若 `paddleocr` 在你的 Windows 環境安裝卡住，可先用 `tesseract` 快速驗證 OCR 流程，但正式版仍建議回到 PaddleOCR。
- 若 Chroma 持久化出現問題，改用 `faiss-cpu` 也是合理退路。

## 9. 最終建議

我建議採用這個順序：

1. `Ollama + qwen2.5 + pypdf + Chroma + local embedding` 做出純文字 PDF QA
2. 加入 `pdf2image + PaddleOCR`
3. 只有在 OCR 對特定頁型效果差時，才加 `minicpm-v` 或 `qwen2.5vl`

這比一開始就把 OCR、VLM、Web UI 全部攤進來更穩，且更符合你的硬體與「完全本地」目標。

## 10. 參考資料

- Ollama Windows: https://docs.ollama.com/windows
- Ollama Chat API: https://docs.ollama.com/api/chat
- Ollama Embeddings API: https://docs.ollama.com/api/embed
- Ollama qwen2.5: https://ollama.com/library/qwen2.5
- Ollama minicpm-v: https://ollama.com/library/minicpm-v
- Ollama qwen2.5vl: https://ollama.com/library/qwen2.5vl
- pypdf text extraction: https://pypdf.readthedocs.io/en/stable/user/extract-text.html
- pdf2image installation: https://pdf2image.readthedocs.io/en/latest/installation.html
- PaddleOCR quick start: https://www.paddleocr.ai/v3.0.3/en/quick_start.html
- Chroma repository: https://github.com/chroma-core/chroma

## 11. 與原始計畫相比的主要調整

- 保留原本的整體方向。
- 把 embedding 改成優先走 Ollama 本地 API。
- 把 VLM 從主流程降為選配補強。
- 補上 Windows 的 Poppler / PaddleOCR 安裝風險。
- 對 Chroma 加入版本鎖定與替代方案。
- 把專案切成 `v0.1 -> v0.2 -> v0.3`，降低第一版失敗機率。
