from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    ollama_chat_model: str = Field(default="qwen2.5:7b")
    ollama_embed_model: str = Field(default="nomic-embed-text")
    ollama_vlm_model: str = Field(default="minicpm-v:8b")
    data_dir: Path = Field(default=Path("./data"))
    chunk_size: int = Field(default=700)
    chunk_overlap: int = Field(default=100)
    top_k: int = Field(default=3)
    scan_text_threshold: int = Field(default=80)

    @property
    def indexes_dir(self) -> Path:
        return self.data_dir / "indexes"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def docs_dir(self) -> Path:
        return self.data_dir / "documents"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.indexes_dir.mkdir(parents=True, exist_ok=True)
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    settings.cache_dir.mkdir(parents=True, exist_ok=True)
    settings.docs_dir.mkdir(parents=True, exist_ok=True)
    return settings
