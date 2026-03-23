from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class PageContent:
    page_number: int
    text: str
    source_type: str
    image_path: str | None = None


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    page_number: int
    text: str
    source_type: str
    image_path: str | None = None
    embedding: list[float] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Chunk":
        return cls(**data)


@dataclass
class DocumentIndex:
    doc_id: str
    source_path: str
    file_name: str
    file_hash: str
    source_kind: str
    created_at: str
    chunk_size: int
    chunk_overlap: int
    chunks: list[Chunk]

    def to_dict(self, include_embeddings: bool = True) -> dict[str, Any]:
        payload = asdict(self)
        payload["chunks"] = []
        for chunk in self.chunks:
            item = chunk.to_dict()
            if not include_embeddings:
                item["embedding"] = []
            payload["chunks"].append(item)
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocumentIndex":
        data = dict(data)
        data["chunks"] = [Chunk.from_dict(chunk) for chunk in data["chunks"]]
        return cls(**data)

    @property
    def path(self) -> Path:
        return Path(self.source_path)
