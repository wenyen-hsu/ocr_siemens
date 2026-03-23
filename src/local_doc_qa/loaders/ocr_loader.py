from __future__ import annotations

import shutil
from pathlib import Path

from pdf2image import convert_from_path
from PIL import Image

from local_doc_qa.models import PageContent


class OcrUnavailableError(RuntimeError):
    pass


class OcrEngine:
    def __init__(self) -> None:
        try:
            from paddleocr import PaddleOCR
        except Exception as exc:
            raise OcrUnavailableError(
                "PaddleOCR runtime is incomplete. Install OCR dependencies with "
                "`bash scripts/bootstrap-macos.sh --ocr` or "
                "`powershell -ExecutionPolicy Bypass -File scripts/bootstrap-windows.ps1 -Ocr`, or install both "
                "`paddlepaddle` and `paddleocr` into the active environment."
            ) from exc

        self._engine = PaddleOCR(use_angle_cls=True, lang="ch")

    def image_to_text(self, image_path: Path) -> str:
        result = self._engine.ocr(str(image_path), cls=True)
        lines: list[str] = []
        for entry in result or []:
            for item in entry or []:
                try:
                    lines.append(item[1][0])
                except (IndexError, TypeError):
                    continue
        return "\n".join(lines).strip()


def ensure_poppler_installed() -> None:
    if shutil.which("pdftoppm") is None:
        raise OcrUnavailableError(
            "Poppler was not found. Install Poppler and ensure `pdftoppm` is on PATH."
        )


def extract_pdf_via_ocr(path: Path, cache_dir: Path, engine: OcrEngine) -> list[PageContent]:
    ensure_poppler_installed()
    page_cache_dir = cache_dir / path.stem
    page_cache_dir.mkdir(parents=True, exist_ok=True)
    images = convert_from_path(str(path))
    pages: list[PageContent] = []
    for index, image in enumerate(images, start=1):
        image_path = page_cache_dir / f"page_{index:03d}.jpg"
        image.save(image_path, "JPEG")
        text = engine.image_to_text(image_path)
        pages.append(
            PageContent(
                page_number=index,
                text=text,
                source_type="ocr_pdf",
                image_path=str(image_path),
            )
        )
    return pages


def extract_image_via_ocr(path: Path, engine: OcrEngine) -> list[PageContent]:
    with Image.open(path) as image:
        image.verify()
    text = engine.image_to_text(path)
    return [
        PageContent(
            page_number=1,
            text=text,
            source_type="ocr_image",
            image_path=str(path),
        )
    ]
