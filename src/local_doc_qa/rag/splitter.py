from __future__ import annotations

from local_doc_qa.models import Chunk, PageContent


def _sanitize_text(text: str) -> str:
    cleaned = []
    for char in text:
        if char == "\x00":
            continue
        if char.isprintable() or char.isspace():
            cleaned.append(char)
    return "".join(cleaned)


def split_pages(
    doc_id: str,
    pages: list[PageContent],
    chunk_size: int,
    chunk_overlap: int,
) -> list[Chunk]:
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    chunks: list[Chunk] = []
    stride = chunk_size - chunk_overlap
    for page in pages:
        normalized = " ".join(_sanitize_text(page.text).split())
        if not normalized:
            continue
        for offset in range(0, len(normalized), stride):
            piece = normalized[offset : offset + chunk_size].strip()
            if not piece:
                continue
            chunk_id = f"{doc_id}-p{page.page_number:03d}-{offset}"
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    page_number=page.page_number,
                    text=piece,
                    source_type=page.source_type,
                    image_path=page.image_path,
                )
            )
    return chunks
