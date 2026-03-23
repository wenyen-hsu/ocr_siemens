from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import requests


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, base_url: str, timeout: int = 300) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        response = requests.post(
            f"{self.base_url}{endpoint}",
            json=payload,
            timeout=self.timeout,
        )
        if response.status_code >= 400:
            raise OllamaError(f"Ollama request failed: {response.status_code} {response.text}")
        return response.json()

    def healthcheck(self) -> bool:
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            return response.status_code == 200
        except requests.RequestException:
            return False

    def list_models(self) -> list[str]:
        response = requests.get(f"{self.base_url}/api/tags", timeout=self.timeout)
        if response.status_code >= 400:
            raise OllamaError(f"Ollama request failed: {response.status_code} {response.text}")
        data = response.json()
        return [item["name"] for item in data.get("models", [])]

    def embed(self, model: str, text: str) -> list[float]:
        data = self._post("/api/embed", {"model": model, "input": text})
        embeddings = data.get("embeddings", [])
        if not embeddings:
            raise OllamaError("No embeddings returned from Ollama.")
        return embeddings[0]

    def chat(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        image_paths: list[Path] | None = None,
    ) -> str:
        user_message: dict[str, Any] = {"role": "user", "content": user_prompt}
        if image_paths:
            user_message["images"] = [self._encode_image(path) for path in image_paths]
        payload = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                user_message,
            ],
        }
        data = self._post("/api/chat", payload)
        message = data.get("message", {})
        content = message.get("content")
        if not content:
            raise OllamaError("No chat content returned from Ollama.")
        return content

    @staticmethod
    def _encode_image(path: Path) -> str:
        return base64.b64encode(path.read_bytes()).decode("ascii")
