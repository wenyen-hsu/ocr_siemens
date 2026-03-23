from __future__ import annotations

import math
from pathlib import Path
from typing import Any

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
    def __init__(self, indexes_dir: Path, chroma_dir: Path) -> None:
        self.indexes_dir = indexes_dir
        self.chroma_dir = chroma_dir
        self._collection = self._init_collection()

    def _init_collection(self) -> Any | None:
        try:
            import chromadb
        except ImportError:
            return None

        client = chromadb.PersistentClient(path=str(self.chroma_dir))
        return client.get_or_create_collection(
            name="document_chunks",
            metadata={"hnsw:space": "cosine"},
        )

    def index_path(self, doc_id: str) -> Path:
        return self.indexes_dir / f"{doc_id}.json"

    def save(self, index: DocumentIndex) -> Path:
        path = self.index_path(index.doc_id)
        write_json(path, index.to_dict(include_embeddings=False))
        if self._collection is not None:
            self._collection.delete(where={"doc_id": index.doc_id})
            self._collection.upsert(
                ids=[chunk.chunk_id for chunk in index.chunks],
                documents=[chunk.text for chunk in index.chunks],
                embeddings=[chunk.embedding for chunk in index.chunks],
                metadatas=[self._chunk_metadata(chunk) for chunk in index.chunks],
            )
        return path

    @property
    def backend_name(self) -> str:
        return "chroma" if self._collection is not None else "legacy-json"

    def load(self, doc_id: str) -> DocumentIndex:
        return DocumentIndex.from_dict(read_json(self.index_path(doc_id)))

    def exists(self, doc_id: str) -> bool:
        return self.index_path(doc_id).exists()

    def list_doc_ids(self) -> list[str]:
        return sorted(path.stem for path in self.indexes_dir.glob("*.json"))

    def find_by_file_hash(self, file_hash: str) -> list[DocumentIndex]:
        matches: list[DocumentIndex] = []
        for doc_id in self.list_doc_ids():
            try:
                index = self.load(doc_id)
            except Exception:  # noqa: BLE001
                continue
            if index.file_hash == file_hash:
                matches.append(index)
        return matches

    def search(self, doc_id: str, query_embedding: list[float], top_k: int) -> list[tuple[float, Chunk]]:
        if self._collection is not None:
            return self._search_chroma(doc_id, query_embedding, top_k)
        return self._search_legacy(doc_id, query_embedding, top_k)

    def _search_legacy(self, doc_id: str, query_embedding: list[float], top_k: int) -> list[tuple[float, Chunk]]:
        index = self.load(doc_id)
        scored = [
            (cosine_similarity(query_embedding, chunk.embedding), chunk)
            for chunk in index.chunks
            if chunk.embedding
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:top_k]

    def _search_chroma(self, doc_id: str, query_embedding: list[float], top_k: int) -> list[tuple[float, Chunk]]:
        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"doc_id": doc_id},
            include=["documents", "metadatas", "distances"],
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        matches: list[tuple[float, Chunk]] = []
        for document, metadata, distance in zip(documents, metadatas, distances):
            score = 1 - float(distance)
            matches.append((score, self._chunk_from_chroma(document, metadata)))
        return matches

    @staticmethod
    def _chunk_metadata(chunk: Chunk) -> dict[str, Any]:
        return {
            "chunk_id": chunk.chunk_id,
            "doc_id": chunk.doc_id,
            "page_number": chunk.page_number,
            "source_type": chunk.source_type,
            "image_path": chunk.image_path or "",
        }

    @staticmethod
    def _chunk_from_chroma(document: str, metadata: dict[str, Any]) -> Chunk:
        image_path = metadata.get("image_path") or None
        return Chunk(
            chunk_id=str(metadata["chunk_id"]),
            doc_id=str(metadata["doc_id"]),
            page_number=int(metadata["page_number"]),
            text=document,
            source_type=str(metadata["source_type"]),
            image_path=image_path,
            embedding=[],
        )
