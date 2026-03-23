from __future__ import annotations

from pathlib import Path

import typer

from local_doc_qa.config import get_settings
from local_doc_qa.loaders.ocr_loader import OcrUnavailableError
from local_doc_qa.service import DocumentQaService

app = typer.Typer(help="Local PDF / image QA over Ollama.")


def get_service() -> DocumentQaService:
    return DocumentQaService(get_settings())


@app.command()
def doctor() -> None:
    """Check Ollama connectivity and list downloaded models."""
    service = get_service()
    result = service.doctor()
    typer.echo(f"Ollama reachable: {result['ollama_reachable']}")
    typer.echo(f"Vector backend: {result['vector_backend']}")
    models = result.get("models", [])
    if models:
        typer.echo("Downloaded models:")
        for model in models:
            typer.echo(f"  - {model}")


@app.command()
def ingest(
    file_path: Path = typer.Argument(..., exists=True, readable=True, resolve_path=True),
    force_ocr: bool = typer.Option(False, help="Force OCR for PDFs."),
    skip_existing: bool = typer.Option(True, help="Skip files already indexed by file hash."),
) -> None:
    """Create a local index for a PDF or image."""
    service = get_service()
    service.ensure_ollama_available()
    try:
        index, skipped = service.ingest_with_status(
            file_path,
            force_ocr=force_ocr,
            skip_existing=skip_existing,
        )
    except OcrUnavailableError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=2)

    if skipped:
        typer.echo(f"Skipped existing document: {index.doc_id}")
        return

    typer.echo(f"Indexed document: {index.doc_id}")
    typer.echo(f"Source kind: {index.source_kind}")
    typer.echo(f"Chunks: {len(index.chunks)}")


@app.command("ingest-dir")
def ingest_dir(
    folder_path: Path = typer.Argument(..., exists=True, readable=True, resolve_path=True),
    force_ocr: bool = typer.Option(False, help="Force OCR for PDFs."),
    recursive: bool = typer.Option(True, help="Recursively scan subdirectories."),
    skip_existing: bool = typer.Option(True, help="Skip files already indexed by file hash."),
) -> None:
    """Create local indexes for all supported files in a directory."""
    service = get_service()
    service.ensure_ollama_available()

    try:
        files = service.iter_supported_files(folder_path, recursive=recursive)
    except NotADirectoryError:
        typer.echo(f"Error: {folder_path} is not a directory.", err=True)
        raise typer.Exit(code=2)

    if not files:
        typer.echo("No supported files found.")
        raise typer.Exit(code=0)

    typer.echo(f"Found {len(files)} supported files.")
    indexed = 0
    skipped = 0
    failed = 0

    for file_path in files:
        try:
            index, was_skipped = service.ingest_with_status(
                file_path,
                force_ocr=force_ocr,
                skip_existing=skip_existing,
            )
            if was_skipped:
                skipped += 1
                typer.echo(f"[SKIP] {file_path} -> {index.doc_id}")
                continue
            indexed += 1
            typer.echo(f"[OK] {file_path} -> {index.doc_id}")
        except OcrUnavailableError as exc:
            failed += 1
            typer.echo(f"[ERROR] {file_path} -> {exc}", err=True)
        except Exception as exc:  # noqa: BLE001
            failed += 1
            typer.echo(f"[ERROR] {file_path} -> {exc}", err=True)

    typer.echo("")
    typer.echo(f"Indexed: {indexed}")
    typer.echo(f"Skipped: {skipped}")
    typer.echo(f"Failed: {failed}")

@app.command()
def list_docs() -> None:
    """List indexed documents."""
    service = get_service()
    for doc_id in service.list_documents():
        typer.echo(doc_id)


@app.command()
def ask(
    doc_id: str = typer.Argument(..., help="Document ID returned by ingest."),
    question: str = typer.Argument(..., help="Question to ask."),
) -> None:
    """Ask a single question against an indexed document."""
    service = get_service()
    service.ensure_ollama_available()
    answer, citations = service.answer(doc_id, question)
    typer.echo(answer)
    typer.echo("")
    typer.echo("References:")
    for citation in citations:
        typer.echo(f"  - {citation}")


@app.command("ask-image")
def ask_image(
    image_path: Path = typer.Argument(..., exists=True, readable=True, resolve_path=True),
    question: str = typer.Argument(..., help="Question to ask about the image."),
) -> None:
    """Ask a direct question against an image using the configured VLM."""
    service = get_service()
    service.ensure_ollama_available()
    answer = service.answer_image(image_path, question)
    typer.echo(answer)


@app.command()
def chat(
    doc_id: str = typer.Argument(..., help="Document ID returned by ingest."),
) -> None:
    """Open a basic interactive chat loop."""
    service = get_service()
    service.ensure_ollama_available()
    typer.echo("Enter your question. Type /exit to quit.")
    while True:
        question = typer.prompt("Q").strip()
        if question in {"/exit", "exit", "quit"}:
            break
        if not question:
            continue
        answer, citations = service.answer(doc_id, question)
        typer.echo(f"\n{answer}\n")
        typer.echo("References:")
        for citation in citations:
            typer.echo(f"  - {citation}")
        typer.echo("")


if __name__ == "__main__":
    app()
