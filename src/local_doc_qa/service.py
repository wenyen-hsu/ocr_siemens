from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from local_doc_qa.config import Settings
from local_doc_qa.llm.ollama_client import OllamaClient
from local_doc_qa.loaders.ocr_loader import OcrEngine, OcrUnavailableError, extract_image_via_ocr, extract_pdf_via_ocr
from local_doc_qa.loaders.pdf_loader import extract_pdf_text
from local_doc_qa.models import DocumentIndex, PageContent
from local_doc_qa.rag.splitter import split_pages
from local_doc_qa.rag.vector_store import LocalVectorStore
from local_doc_qa.utils import sha256_file, slugify_filename


SYSTEM_PROMPT = """你是文件問答助手。你只能根據提供的 context 回答問題。
若 context 不足，明確回答你不知道，並指出缺少哪些資訊。
回答時盡量簡潔，且優先引用頁碼。"""


class DocumentQaService:
    SUPPORTED_SUFFIXES = {".pdf", ".jpg", ".jpeg", ".png", ".bmp", ".webp"}

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.ollama = OllamaClient(settings.ollama_base_url)
        self.store = LocalVectorStore(settings.indexes_dir, settings.chroma_dir)

    def _needs_ocr(self, pages: list[PageContent], force_ocr: bool) -> bool:
        if force_ocr:
            return True
        extracted_chars = sum(len(page.text.strip()) for page in pages)
        return extracted_chars < self.settings.scan_text_threshold

    def _load_pages(self, path: Path, force_ocr: bool) -> tuple[str, list[PageContent]]:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            pages = extract_pdf_text(path)
            if self._needs_ocr(pages, force_ocr):
                engine = OcrEngine()
                return "pdf_ocr", extract_pdf_via_ocr(path, self.settings.cache_dir, engine)
            return "pdf_text", pages
        if suffix in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
            engine = OcrEngine()
            return "image_ocr", extract_image_via_ocr(path, engine)
        raise ValueError(f"Unsupported file type: {path.suffix}")

    def ingest(self, file_path: Path, force_ocr: bool = False) -> DocumentIndex:
        path = file_path.expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(path)

        file_hash = sha256_file(path)
        source_kind, pages = self._load_pages(path, force_ocr=force_ocr)
        doc_id = f"{slugify_filename(path)}-{source_kind}-{file_hash[:8]}"
        chunks = split_pages(
            doc_id=doc_id,
            pages=pages,
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
        )
        if not chunks:
            raise RuntimeError("No text could be extracted from the document.")

        for chunk in chunks:
            chunk.embedding = self.ollama.embed(self.settings.ollama_embed_model, chunk.text)

        index = DocumentIndex(
            doc_id=doc_id,
            source_path=str(path),
            file_name=path.name,
            file_hash=file_hash,
            source_kind=source_kind,
            created_at=datetime.now(timezone.utc).isoformat(),
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            chunks=chunks,
        )
        self.store.save(index)
        return index

    def ingest_with_status(
        self,
        file_path: Path,
        *,
        force_ocr: bool = False,
        skip_existing: bool = False,
    ) -> tuple[DocumentIndex, bool]:
        path = file_path.expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(path)

        file_hash = sha256_file(path)
        if skip_existing:
            existing = self.store.find_by_file_hash(file_hash)
            if existing:
                existing.sort(key=lambda item: item.created_at, reverse=True)
                return existing[0], True

        return self.ingest(path, force_ocr=force_ocr), False

    def iter_supported_files(self, folder_path: Path, recursive: bool = True) -> list[Path]:
        path = folder_path.expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(path)
        if not path.is_dir():
            raise NotADirectoryError(path)

        pattern = "**/*" if recursive else "*"
        files = [
            item
            for item in path.glob(pattern)
            if item.is_file() and item.suffix.lower() in self.SUPPORTED_SUFFIXES
        ]
        return sorted(files)

    def list_documents(self) -> list[str]:
        return self.store.list_doc_ids()

    def list_document_summaries(self) -> list[dict[str, str]]:
        summaries: list[dict[str, str]] = []
        for doc_id in self.list_documents():
            try:
                index = self.store.load(doc_id)
            except Exception:  # noqa: BLE001
                continue
            summaries.append(
                {
                    "doc_id": index.doc_id,
                    "file_name": index.file_name,
                    "source_kind": index.source_kind,
                    "source_path": index.source_path,
                    "created_at": index.created_at,
                }
            )
        summaries.sort(key=lambda item: item["created_at"], reverse=True)
        return summaries

    def answer(self, doc_id: str, question: str) -> tuple[str, list[str]]:
        query_embedding = self.ollama.embed(self.settings.ollama_embed_model, question)
        matches = self.store.search(doc_id, query_embedding, top_k=self.settings.top_k)
        if not matches:
            raise RuntimeError(f"No chunks found for document: {doc_id}")

        context_parts = []
        citations = []
        for score, chunk in matches:
            context_parts.append(
                f"[page={chunk.page_number} score={score:.3f} source={chunk.source_type}]\n{chunk.text}"
            )
            citation = f"p.{chunk.page_number} ({chunk.source_type})"
            if chunk.image_path:
                citation = f"{citation} -> {chunk.image_path}"
            citations.append(citation)

        user_prompt = (
            "以下是文件片段 context:\n\n"
            + "\n\n".join(context_parts)
            + f"\n\n問題：{question}\n\n請以繁體中文回答，並在回答末尾附上參考頁碼。"
        )
        answer = self.ollama.chat(
            model=self.settings.ollama_chat_model,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )
        return answer, citations

    def answer_image(self, image_path: Path, question: str) -> str:
        path = image_path.expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(path)
        system_prompt = (
            "你是多模態文件分析助手。請根據圖片內容回答，若看不清楚就直接說明限制。"
        )
        return self.ollama.chat(
            model=self.settings.ollama_vlm_model,
            system_prompt=system_prompt,
            user_prompt=question,
            image_paths=[path],
        )

    def ensure_ollama_available(self) -> None:
        if not self.ollama.healthcheck():
            raise RuntimeError(
                "Ollama is not reachable. Start it first, for example with `ollama serve`."
            )

    def doctor(self) -> dict[str, object]:
        available = self.ollama.healthcheck()
        result: dict[str, object] = {"ollama_reachable": available}
        if available:
            result["models"] = self.ollama.list_models()
        result["vector_backend"] = self.store.backend_name
        return result
