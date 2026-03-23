from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from local_doc_qa.models import PageContent


def extract_pdf_text(path: Path) -> list[PageContent]:
    reader = PdfReader(str(path))
    pages: list[PageContent] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append(
            PageContent(
                page_number=index,
                text=text.strip(),
                source_type="pdf_text",
            )
        )
    return pages
