"""Thin async client for any OpenAI-compatible API (OpenRouter by default)."""

import logging

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.config import Settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """The provider could not be reached or returned something unusable."""


class LLMClient:
    def __init__(self, config: Settings) -> None:
        self.config = config

    async def complete_json(self, system: str, user: str) -> str:
        """Return the model's reply text, requested as a JSON object."""
        data = await self._post(
            "/chat/completions",
            {
                "model": self.config.llm_model,
                "temperature": 0,  # the same answer should get the same mark
                "max_tokens": 1500,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
        )
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise LLMError("Unexpected completion response") from error
        if not content:
            raise LLMError("Empty completion")
        return content

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per input text, in the same order."""
        data = await self._post(
            "/embeddings", {"model": self.config.embedding_model, "input": texts}
        )
        try:
            rows = sorted(data["data"], key=lambda row: row["index"])
            vectors = [row["embedding"] for row in rows]
        except (KeyError, TypeError) as error:
            raise LLMError("Unexpected embedding response") from error
        if len(vectors) != len(texts):
            raise LLMError("Embedding count does not match input count")
        return vectors

    async def _post(self, path: str, payload: dict) -> dict:
        try:
            return await self._send(path, payload)
        except (httpx.HTTPError, ValueError) as error:
            raise LLMError(f"Request to {path} failed: {type(error).__name__}") from error

    @retry(
        retry=retry_if_exception_type(httpx.HTTPError),
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, max=4),
        reraise=True,
    )
    async def _send(self, path: str, payload: dict) -> dict:
        async with httpx.AsyncClient(timeout=self.config.llm_timeout_seconds) as client:
            response = await client.post(
                f"{self.config.llm_base_url}{path}",
                headers={"Authorization": f"Bearer {self.config.llm_api_key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        logger.info("llm_usage path=%s usage=%s", path, data.get("usage"))
        return data
