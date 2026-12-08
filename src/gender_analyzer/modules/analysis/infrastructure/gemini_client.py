"""Gemini generateContent over HTTP, JSON answers only (decision 0008.46: no google-genai SDK)."""

import aiohttp

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com"


class GeminiError(Exception):
    def __init__(self, status: int | None, message: str) -> None:
        super().__init__(f"{status} {message}" if status else message)
        self.status = status


class GeminiClient:
    def __init__(
        self, api_key: str, *, base_url: str = GEMINI_BASE_URL, timeout: float = 60.0
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = aiohttp.ClientTimeout(total=timeout)

    async def generate_json(self, model: str, prompt: str) -> str:
        """Return the first candidate's text. The key goes in a header, never in the URL."""
        if not self._api_key:
            raise GeminiError(None, "GEMINI_API_KEY is not set")
        url = f"{self._base_url}/v1beta/models/{model}:generateContent"
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        try:
            async with (
                aiohttp.ClientSession(timeout=self._timeout) as session,
                session.post(url, json=body, headers={"x-goog-api-key": self._api_key}) as resp,
            ):
                try:
                    payload = await resp.json(content_type=None)
                except ValueError as exc:
                    raise GeminiError(resp.status, "answer is not JSON") from exc
                if resp.status >= 400:
                    error = payload.get("error") if isinstance(payload, dict) else None
                    message = error.get("message", "") if isinstance(error, dict) else ""
                    raise GeminiError(resp.status, str(message)[:200])
        except TimeoutError as exc:
            raise GeminiError(None, "request timed out") from exc
        except aiohttp.ClientError as exc:
            raise GeminiError(None, f"network error: {type(exc).__name__}") from exc

        candidates = payload.get("candidates") if isinstance(payload, dict) else None
        if not candidates:
            raise GeminiError(None, "answer has no candidates")
        parts = (candidates[0].get("content") or {}).get("parts") or [{}]
        text = parts[0].get("text")
        if not text:
            raise GeminiError(None, "answer has no text")
        return str(text)
