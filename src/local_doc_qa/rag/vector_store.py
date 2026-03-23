from __future__ import annotations

import math
from pathlib import Path

from local_doc_qa.models import Chunk, DocumentIndex
from local_doc_qa.utils import read_json, write_json


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError("Embedding dimensions do not match.")
    numerator = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return numerator / (norm_a * norm_b)


class LocalVectorStore:
    def __init__(self, indexes_dir: Path) -> None:
        self.indexes_dir = indexes_dir

    def index_path(self, doc_id: str) -> Path:
        return self.indexes_dir / f"{doc_id}.json"

    def save(self, index: DocumentIndex) -> Path:
        path = self.index_path(index.doc_id)
        write_json(path, index.to_dict())
        return path

    def load(self, doc_id: str) -> DocumentIndex:
        return DocumentIndex.from_dict(read_json(self.index_path(doc_id)))

    def exists(self, doc_id: str) -> bool:
        return self.index_path(doc_id).exists()

    def list_doc_ids(self) -> list[str]:
        return sorted(path.stem for path in self.indexes_dir.glob("*.json"))

    def search(self, doc_id: str, query_embedding: list[float], top_k: int) -> list[tuple[float, Chunk]]:
        index = self.load(doc_id)
        scored = [
            (cosine_similarity(query_embedding, chunk.embedding), chunk)
            for chunk in index.chunks
            if chunk.embedding
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:top_k]
