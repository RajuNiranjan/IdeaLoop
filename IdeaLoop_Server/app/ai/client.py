"""Reusable async OpenAI client with graceful configuration checks and structured output validation."""

import json
from typing import TypeVar

from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.core.exceptions import BadRequestError, ExternalServiceUnavailableError
from app.core.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


class OpenAIClientWrapper:
    """Wrapper over OpenAI AsyncOpenAI SDK ensuring safe error handling and schema validation."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        default_model: str | None = None,
        default_embedding_model: str | None = None,
    ) -> None:
        self._api_key = api_key if api_key is not None else settings.OPENAI_API_KEY
        self._base_url = base_url if base_url is not None else settings.OPENAI_BASE_URL
        self._default_model = default_model
        self._default_embedding_model = default_embedding_model
        self._client: AsyncOpenAI | None = None

    @classmethod
    async def for_session(cls, session) -> "OpenAIClientWrapper":
        """Build an AI client honoring SUPERADMIN runtime ai_settings."""
        from app.services.admin_service import get_runtime_ai_settings

        cfg = await get_runtime_ai_settings(session)
        if not cfg.get("ai_enabled", True):
            raise ExternalServiceUnavailableError(
                "AI features are currently disabled by an administrator."
            )
        return cls(
            base_url=str(cfg.get("base_url") or ""),
            default_model=str(cfg.get("evaluation_model") or settings.OPENAI_MODEL),
            default_embedding_model=str(
                cfg.get("embedding_model") or settings.OPENAI_EMBEDDING_MODEL
            ),
        )

    def _get_client(self) -> AsyncOpenAI:
        if not self._api_key or not self._api_key.strip():
            raise ExternalServiceUnavailableError(
                "OpenAI integration is not configured. Set OPENAI_API_KEY to enable AI features."
            )
        if self._client is None:
            resolved_base_url = (
                self._base_url.strip()
                if self._base_url and self._base_url.strip()
                else "https://api.openai.com/v1"
            )
            self._client = AsyncOpenAI(
                api_key=self._api_key,
                base_url=resolved_base_url,
                timeout=float(settings.OPENAI_TIMEOUT_SECONDS),
            )
        return self._client

    @staticmethod
    def _strip_json_fences(raw_text: str) -> str:
        text = raw_text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return text

    async def generate_structured_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        model: str | None = None,
        temperature: float = 0.2,
    ) -> tuple[T, str]:
        """Call chat completions with JSON output and validate against a Pydantic v2 schema."""
        client = self._get_client()
        target_model = model or self._default_model or settings.OPENAI_MODEL

        try:
            completion = await client.chat.completions.create(
                model=target_model,
                temperature=temperature,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except OpenAIError as exc:
            logger.error(
                "OpenAI API request failed",
                extra={"extra_fields": {"model": target_model, "error": str(exc)}},
            )
            raise ExternalServiceUnavailableError(
                "AI service request failed. Please try again later."
            ) from exc

        content = completion.choices[0].message.content if completion.choices else None
        if not content:
            raise BadRequestError("AI model returned an empty response.")

        try:
            raw_data = json.loads(self._strip_json_fences(content))
            validated = response_model.model_validate(raw_data)
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.warning(
                "Malformed AI structured output rejected",
                extra={"extra_fields": {"model": target_model, "error": str(exc)}},
            )
            raise BadRequestError(
                "AI response failed structured validation and was rejected safely."
            ) from exc

        return validated, target_model

    async def create_embedding(
        self, text: str, *, model: str | None = None
    ) -> tuple[list[float], str]:
        """Generate a vector embedding for semantic similarity detection."""
        client = self._get_client()
        target_model = model or self._default_embedding_model or settings.OPENAI_EMBEDDING_MODEL

        try:
            response = await client.embeddings.create(
                model=target_model,
                input=text,
                dimensions=settings.OPENAI_EMBEDDING_DIMENSIONS,
            )
        except OpenAIError as exc:
            logger.error(
                "OpenAI embedding request failed",
                extra={"extra_fields": {"model": target_model, "error": str(exc)}},
            )
            raise ExternalServiceUnavailableError(
                "Embedding service request failed. Please try again later."
            ) from exc

        if not response.data:
            raise BadRequestError("Embedding API returned no vector data.")

        return list(response.data[0].embedding), target_model
