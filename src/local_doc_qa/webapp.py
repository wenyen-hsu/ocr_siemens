from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from local_doc_qa.config import get_settings
from local_doc_qa.loaders.ocr_loader import OcrUnavailableError
from local_doc_qa.service import DocumentQaService

app = FastAPI(title="local-doc-qa")
templates = Jinja2Templates(directory=str(Path(__file__).with_name("templates")))


def get_service() -> DocumentQaService:
    return DocumentQaService(get_settings())


def _safe_upload_path(root: Path, original_name: str) -> Path:
    candidate = Path(original_name)
    safe_parts = [part for part in candidate.parts if part not in {"", ".", ".."}]
    if not safe_parts:
        safe_parts = ["upload.bin"]
    return root.joinpath(*safe_parts)


def _persist_uploads(service: DocumentQaService, files: list[UploadFile]) -> list[Path]:
    batch_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    upload_root = service.settings.docs_dir / "uploads" / batch_id
    saved_paths: list[Path] = []
    for upload in files:
        if not upload.filename:
            continue
        destination = _safe_upload_path(upload_root, upload.filename)
        if destination.suffix.lower() not in service.SUPPORTED_SUFFIXES:
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as handle:
            shutil.copyfileobj(upload.file, handle)
        saved_paths.append(destination)
    return saved_paths


def render_home(
    request: Request,
    *,
    message: str = "",
    error: str = "",
    selected_doc_id: str = "",
    answer: str = "",
    citations: list[str] | None = None,
    question: str = "",
    folder_path: str = "",
    upload_summary: str = "",
) -> object:
    service = get_service()
    doctor = service.doctor()
    documents = service.list_document_summaries()
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "doctor": doctor,
            "documents": documents,
            "message": message,
            "error": error,
            "selected_doc_id": selected_doc_id,
            "answer": answer,
            "citations": citations or [],
            "question": question,
            "folder_path": folder_path,
            "upload_summary": upload_summary,
        },
    )


@app.get("/")
def home(
    request: Request,
    message: str = "",
    error: str = "",
    selected_doc_id: str = "",
    upload_summary: str = "",
) -> object:
    return render_home(
        request,
        message=message,
        error=error,
        selected_doc_id=selected_doc_id,
        upload_summary=upload_summary,
    )


@app.post("/ingest-dir")
def ingest_dir(
    request: Request,
    folder_path: str = Form(...),
    force_ocr: bool = Form(False),
    recursive: bool = Form(True),
    skip_existing: bool = Form(True),
) -> object:
    service = get_service()
    try:
        service.ensure_ollama_available()
        files = service.iter_supported_files(Path(folder_path), recursive=recursive)
        if not files:
            return render_home(request, error="No supported files found.", folder_path=folder_path)

        indexed = 0
        skipped = 0
        failed = 0
        last_doc_id = ""
        for file_path in files:
            try:
                index, was_skipped = service.ingest_with_status(
                    file_path,
                    force_ocr=force_ocr,
                    skip_existing=skip_existing,
                )
                if was_skipped:
                    skipped += 1
                    last_doc_id = index.doc_id
                    continue
                indexed += 1
                last_doc_id = index.doc_id
            except Exception:  # noqa: BLE001
                failed += 1

        params = urlencode(
            {
                "message": f"Indexed {indexed} files. Skipped {skipped}. Failed {failed}.",
                "selected_doc_id": last_doc_id,
            }
        )
        return RedirectResponse(url=f"/?{params}", status_code=303)
    except (FileNotFoundError, NotADirectoryError):
        return render_home(request, error="Folder not found or is not a directory.", folder_path=folder_path)
    except OcrUnavailableError as exc:
        return render_home(request, error=str(exc), folder_path=folder_path)
    except RuntimeError as exc:
        return render_home(request, error=str(exc), folder_path=folder_path)


@app.post("/ingest-upload")
def ingest_upload(
    request: Request,
    files: list[UploadFile] = File(...),
    force_ocr: bool = Form(False),
    skip_existing: bool = Form(True),
) -> object:
    service = get_service()
    try:
        service.ensure_ollama_available()
        saved_paths = _persist_uploads(service, files)
        if not saved_paths:
            return render_home(request, error="No supported files were uploaded.")

        indexed = 0
        skipped = 0
        failed = 0
        last_doc_id = ""
        for file_path in saved_paths:
            try:
                index, was_skipped = service.ingest_with_status(
                    file_path,
                    force_ocr=force_ocr,
                    skip_existing=skip_existing,
                )
                if was_skipped:
                    skipped += 1
                    last_doc_id = index.doc_id
                    continue
                indexed += 1
                last_doc_id = index.doc_id
            except Exception:  # noqa: BLE001
                failed += 1

        upload_summary = f"Uploaded {len(saved_paths)} files."
        params = urlencode(
            {
                "message": f"Indexed {indexed} uploaded files. Skipped {skipped}. Failed {failed}.",
                "selected_doc_id": last_doc_id,
                "upload_summary": upload_summary,
            }
        )
        return RedirectResponse(url=f"/?{params}", status_code=303)
    except OcrUnavailableError as exc:
        return render_home(request, error=str(exc))
    except RuntimeError as exc:
        return render_home(request, error=str(exc))


@app.post("/ask")
def ask(
    request: Request,
    doc_id: str = Form(...),
    question: str = Form(...),
) -> object:
    service = get_service()
    try:
        service.ensure_ollama_available()
        answer, citations = service.answer(doc_id, question)
        return render_home(
            request,
            selected_doc_id=doc_id,
            answer=answer,
            citations=citations,
            question=question,
            message="Answer generated.",
        )
    except Exception as exc:  # noqa: BLE001
        return render_home(request, error=str(exc), selected_doc_id=doc_id, question=question)
