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
    models = result.get("models", [])
    if models:
        typer.echo("Downloaded models:")
        for model in models:
            typer.echo(f"  - {model}")


@app.command()
def ingest(
    file_path: Path = typer.Argument(..., exists=True, readable=True, resolve_path=True),
    force_ocr: bool = typer.Option(False, help="Force OCR for PDFs."),
) -> None:
    """Create a local index for a PDF or image."""
    service = get_service()
    service.ensure_ollama_available()
    try:
        index = service.ingest(file_path, force_ocr=force_ocr)
    except OcrUnavailableError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=2)

    typer.echo(f"Indexed document: {index.doc_id}")
    typer.echo(f"Source kind: {index.source_kind}")
    typer.echo(f"Chunks: {len(index.chunks)}")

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
