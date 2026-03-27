import os
from typing import Optional

try:
    from google import genai as google_genai  # type: ignore
except Exception:
    google_genai = None

try:
    import google.generativeai as google_generativeai  # type: ignore
except Exception:
    google_generativeai = None


DEFAULT_MODEL = "gemini-1.5-flash"


class GeminiClient:
    """Small wrapper for Gemini text generation with shared defaults."""

    def __init__(self, model_name: Optional[str] = None):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is missing. Set it in your environment or .env file.")

        self.model_name = model_name or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        self._api_key = api_key

        if google_genai is not None:
            self._sdk = "google.genai"
            self._client = google_genai.Client(api_key=self._api_key)
            self._model = None
        elif google_generativeai is not None:
            self._sdk = "google.generativeai"
            google_generativeai.configure(api_key=self._api_key)
            self._model = google_generativeai.GenerativeModel(self.model_name)
            self._client = None
        else:
            raise RuntimeError(
                "No Gemini SDK found. Install google-genai or google-generativeai."
            )

    def generate(self, prompt: str, temperature: float = 0.3, max_output_tokens: int = 256) -> str:
        if self._sdk == "google.genai":
            response = self._client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    "temperature": temperature,
                    "max_output_tokens": max_output_tokens,
                },
            )

            text = getattr(response, "text", None)
            if text:
                return text.strip()
        else:
            response = self._model.generate_content(
                prompt,
                generation_config=google_generativeai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                ),
            )

            text = getattr(response, "text", None)
            if text:
                return text.strip()

            # Handle blocked/empty responses defensively.
            if getattr(response, "candidates", None):
                for candidate in response.candidates:
                    content = getattr(candidate, "content", None)
                    if not content:
                        continue
                    parts = getattr(content, "parts", None) or []
                    joined = "".join(getattr(p, "text", "") for p in parts).strip()
                    if joined:
                        return joined

        return ""
