import os
from typing import Optional

import requests


DEFAULT_MODEL = "llama3.2:1b"
DEFAULT_BASE_URL = "http://localhost:11434"


class LlamaClient:
    """Small wrapper for local Ollama-compatible text generation."""

    def __init__(self, model_name: Optional[str] = None, base_url: Optional[str] = None):
        self.model_name = model_name or os.getenv("LLM_MODEL", DEFAULT_MODEL)
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")

    def generate(self, prompt: str, temperature: float = 0.3, max_output_tokens: int = 256) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_output_tokens,
            },
        }
        response = requests.post(url, json=payload, timeout=120)
        response.raise_for_status()

        data = response.json()
        return (data.get("response") or "").strip()
