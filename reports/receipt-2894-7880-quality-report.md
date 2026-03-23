# Receipt-2894-7880 品質報告

## 測試標的

- 檔案：[Receipt-2894-7880.pdf](/Users/wenhsu/Downloads/Receipt-2894-7880.pdf)
- 頁數：1
- 驗證日期：2026-03-23
- 驗證路線：
  - `pdf_text`
  - `pdf_ocr`

## 結論摘要

這份 PDF 屬於有文字層的文件，最佳處理方式是 `pdf_text`。  
`pdf_ocr` 也能成功取得主要欄位，但資訊密度與乾淨程度略差。

對這份文件的建議排序：

1. `pdf_text`
2. `pdf_ocr`

## 實測結果

### 1. 索引建立

成功建立兩個索引：

- `receipt-2894-7880-pdf_text-6b613767`
- `receipt-2894-7880-pdf_ocr-6b613767`

### 2. 問答比較

測試問題：

`這張收據的重點內容是什麼？請列出商家、日期、金額與付款方式。`

`pdf_text` 回答摘要：

- 商家：`Pollen Robotics SAS (法國波爾多市)`
- 日期：`2026年1月12日`
- 金額：`新台幣329元`
- 付款方式：`Mastercard (卡號以6536開頭)`

`pdf_ocr` 回答摘要：

- 商家：`Pollen Robotics SAS`
- 日期：`2026年1月12日`
- 金額：`新台幣329元`
- 付款方式：`Mastercard`

### 3. 抽取品質比較

`pdf_text` 優點：

- 保留了更多語意細節，例如商家地址、付款尾碼、說明文字。
- 英文與數字欄位表現較完整。
- 對這類原生電子收據更適合作為主路線。

`pdf_text` 缺點：

- 抽出的原始文字中出現了 `NUL` 控制字元殘留。
- 少量特殊字元與 emoji 被保留，對 chunk 品質略有影響。

`pdf_ocr` 優點：

- 核心欄位仍可辨識。
- 對影像型文件有普適性。
- 已成功驗證 `pdf2image + PaddleOCR + RAG` 全鏈路可用。

`pdf_ocr` 缺點：

- 有少量辨識噪音，例如 `POLLEN ? Hugging Face b`、`[L]%0`。
- 中英混排與版面欄位有黏連問題，例如 `Invoice numberREACHYMINI-4978`。
- 相比文字層抽取，欄位語意較不完整。

## 原始內容觀察

### pdf_text

代表片段：

```text
Receipt Invoice number REACHYMINI[NUL]4978 Date paid January 12, 2026
Pollen Robotics SAS
...
Payment method Date Amount paid Receipt number
Mastercard - 6536 January 12, 2026 $329.00 2894[NUL]7880
```

觀察：

- 主要資料正確。
- `receipt number` 與 `invoice number` 都可見。
- 需要補一層文字清理，去除控制字元。

### pdf_ocr

代表片段：

```text
InvoicenumberREACHYMINI-4978 Date paid January 12,2026
Pollen Robotics SAS
...
Payment method Date Amount paid Receipt number
Mastercard-6536 January 12, 2026 $329.00 2894-7880
```

觀察：

- 主要欄位也正確。
- 版面欄位被串接在一起。
- 有 OCR 常見的空白與符號錯誤。

## 準確性評估

以這份收據來看：

- 欄位抽取準確度：
  - `pdf_text`：高
  - `pdf_ocr`：中高

- 內容完整度：
  - `pdf_text`：高
  - `pdf_ocr`：中

- 噪音量：
  - `pdf_text`：低到中
  - `pdf_ocr`：中

- 建議優先級：
  - `pdf_text`：主路線
  - `pdf_ocr`：後備路線

## 對目前方案的評估

目前方案對少量 PDF 是合理的，尤其是：

- 單頁或數頁文件
- 收據、發票、簡報、合約首頁
- 問題是摘要、欄位抽取、重點整理

原因：

- chunk 數少，檢索容易命中。
- 單文件 context 乾淨。
- 如果文件本身有文字層，`pdf_text` 路線品質通常很好。

## 已發現的工程問題

### 1. OCR 依賴缺口

原本只安裝 `paddleocr` 不夠，還需要 `paddlepaddle`。

已修正：

- [bootstrap-macos.sh](/Users/wenhsu/Documents/wenyen/ocr/scripts/bootstrap-macos.sh)
- [ocr_loader.py](/Users/wenhsu/Documents/wenyen/ocr/src/local_doc_qa/loaders/ocr_loader.py)
- [README.md](/Users/wenhsu/Documents/wenyen/ocr/README.md)

### 2. 同檔不同路線索引覆蓋

原本同一份檔案走 `pdf_text` 與 `pdf_ocr` 會共用同一個 `doc_id`。

已修正：

- [service.py](/Users/wenhsu/Documents/wenyen/ocr/src/local_doc_qa/service.py)

現在 `doc_id` 會包含 `source_kind`。

### 3. 文字層清理仍可加強

目前 `pdf_text` 路線仍會保留少量控制字元與特殊符號。

建議下一步：

- ingest 前加一層文字 normalization
- 去除 `\\x00`
- 標準化空白
- 視情況移除不可列印字元

## 對頁數增加的可行性

### 少量 PDF

- 1 到 20 頁：可行，且效果通常不錯。

### 中量 PDF

- 20 到 100 頁：可行，但建索引時間會明顯增加。
- 若是 OCR PDF，耗時會主要卡在 `pdf2image + OCR`。

### 大量 PDF

- 100 頁以上：目前仍可做，但不建議維持 JSON 向量索引。
- 建議升級為 Chroma 或 FAISS，並加入 OCR / 頁面快取。

## 最終建議

目前這套做法對你的目標是合理的：

- 有文字層 PDF：走 `pdf_text`
- 掃描件 PDF：自動切 `pdf_ocr`
- 一般使用者只需要執行：

```bash
.venv/bin/local-doc-qa ingest your.pdf
```

這份收據的實測已經證明兩條路都能跑，且自動分流策略方向正確。
