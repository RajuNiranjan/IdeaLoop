"""Centralized Multi-AI Provider Registry and Orchestration Layer."""

import json
import time
from dataclasses import dataclass
from typing import Any, TypeVar
from uuid import UUID

import httpx
from openai import APITimeoutError, AsyncOpenAI, OpenAIError, RateLimitError
from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BadRequestError, ExternalServiceUnavailableError
from app.core.logging import get_logger
from app.models.ai_execution_log import AIExecutionLog

logger = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class ProviderSpec:
    id: str
    label: str
    supports_embeddings: bool
    default_priority: int
    description: str


PROVIDER_SPECS: dict[str, ProviderSpec] = {
    "openai": ProviderSpec(
        id="openai",
        label="OpenAI",
        supports_embeddings=True,
        default_priority=1,
        description="OpenAI GPT models and text embeddings",
    ),
    "anthropic": ProviderSpec(
        id="anthropic",
        label="Anthropic Claude",
        supports_embeddings=False,
        default_priority=2,
        description="Anthropic Claude reasoning and evaluation models",
    ),
    "gemini": ProviderSpec(
        id="gemini",
        label="Google Gemini",
        supports_embeddings=True,
        default_priority=3,
        description="Google Gemini models and embeddings",
    ),
    "grok": ProviderSpec(
        id="grok",
        label="xAI Grok",
        supports_embeddings=False,
        default_priority=4,
        description="xAI Grok models via xAI API",
    ),
    "nvidia_ultra": ProviderSpec(
        id="nvidia_ultra",
        label="NVIDIA Nemotron 3 Ultra 550B",
        supports_embeddings=False,
        default_priority=1,
        description="Deep idea evaluation, feasibility, business impact, cost/effort, and risk scoring",
    ),
    "nvidia_lightning": ProviderSpec(
        id="nvidia_lightning",
        label="NVIDIA Nemotron 3.5 Lightning 30B",
        supports_embeddings=False,
        default_priority=2,
        description="Fast idea categorization, overlap explanation, and improvement suggestions",
    ),
    "nvidia_embed": ProviderSpec(
        id="nvidia_embed",
        label="NVIDIA Nemotron Embed 1B",
        supports_embeddings=True,
        default_priority=2,
        description="Semantic embeddings for duplicate and overlap detection",
    ),
}


@dataclass
class ResolvedProvider:
    id: str
    label: str
    enabled: bool
    has_api_key: bool
    priority: int
    model: str
    embedding_model: str | None
    base_url: str
    supports_embeddings: bool
    _api_key: str

    @property
    def is_available(self) -> bool:
        return self.enabled and self.has_api_key


def _resolve_provider_credentials(provider_id: str) -> tuple[str, str, str, str | None]:
    """Read API key, base URL, and default models strictly from backend settings/env."""
    if provider_id == "openai":
        # If OPENAI_BASE_URL was pointed at Gemini for legacy single-provider mode,
        # only treat OPENAI_API_KEY as OpenAI if base_url is not Google's endpoint.
        is_legacy_gemini = "generativelanguage.googleapis.com" in (settings.OPENAI_BASE_URL or "")
        api_key = "" if is_legacy_gemini else settings.OPENAI_API_KEY.strip()
        base_url = (
            settings.OPENAI_BASE_URL.strip()
            if settings.OPENAI_BASE_URL and not is_legacy_gemini
            else "https://api.openai.com/v1"
        )
        return api_key, base_url, settings.OPENAI_MODEL, settings.OPENAI_EMBEDDING_MODEL

    if provider_id == "anthropic":
        return (
            settings.ANTHROPIC_API_KEY.strip(),
            settings.ANTHROPIC_BASE_URL.strip() or "https://api.anthropic.com/v1",
            settings.ANTHROPIC_MODEL,
            None,
        )

    if provider_id == "gemini":
        is_legacy_gemini = "generativelanguage.googleapis.com" in (settings.OPENAI_BASE_URL or "")
        api_key = settings.GEMINI_API_KEY.strip() or (
            settings.OPENAI_API_KEY.strip() if is_legacy_gemini else ""
        )
        base_url = (
            settings.GEMINI_BASE_URL.strip()
            or "https://generativelanguage.googleapis.com/v1beta/openai/"
        )
        model = (
            settings.OPENAI_MODEL
            if is_legacy_gemini and settings.OPENAI_MODEL
            else settings.GEMINI_MODEL
        )
        embed_model = (
            settings.OPENAI_EMBEDDING_MODEL
            if is_legacy_gemini and settings.OPENAI_EMBEDDING_MODEL
            else settings.GEMINI_EMBEDDING_MODEL
        )
        return api_key, base_url, model, embed_model

    if provider_id == "grok":
        return (
            settings.XAI_API_KEY.strip(),
            settings.XAI_BASE_URL.strip() or "https://api.x.ai/v1",
            settings.XAI_MODEL,
            None,
        )

    if provider_id == "nvidia_ultra":
        return (
            settings.NVIDIA_ULTRA_API_KEY.strip(),
            settings.NVIDIA_ULTRA_BASE_URL.strip() or "https://integrate.api.nvidia.com/v1",
            settings.NVIDIA_ULTRA_MODEL,
            None,
        )

    if provider_id == "nvidia_lightning":
        return (
            settings.NVIDIA_LIGHTNING_API_KEY.strip(),
            settings.NVIDIA_LIGHTNING_BASE_URL.strip() or "https://integrate.api.nvidia.com/v1",
            settings.NVIDIA_LIGHTNING_MODEL,
            None,
        )

    if provider_id == "nvidia_embed":
        return (
            settings.NVIDIA_EMBED_API_KEY.strip(),
            settings.NVIDIA_EMBED_BASE_URL.strip() or "https://integrate.api.nvidia.com/v1",
            settings.NVIDIA_EMBED_MODEL,
            settings.NVIDIA_EMBED_MODEL,
        )

    return "", "", "", None


def resolve_providers_from_config(ai_cfg: dict[str, Any]) -> list[ResolvedProvider]:
    """Merge DB provider toggles/priorities with backend environment credentials."""
    providers_cfg = ai_cfg.get("providers") or {}
    active_provider = ai_cfg.get("active_provider")
    resolved: list[ResolvedProvider] = []

    for pid, spec in PROVIDER_SPECS.items():
        api_key, base_url, default_model, default_embed = _resolve_provider_credentials(pid)
        p_cfg = providers_cfg.get(pid) if isinstance(providers_cfg, dict) else None

        if isinstance(p_cfg, dict):
            enabled = bool(p_cfg.get("enabled", True))
            priority = int(p_cfg.get("priority", spec.default_priority))
            model = str(p_cfg.get("model") or default_model)
            embed_model = (
                str(p_cfg["embedding_model"])
                if p_cfg.get("embedding_model")
                else default_embed
            )
        else:
            # Backward compatibility: if no per-provider map exists yet, enable providers
            # that have a backend key, prioritizing active_provider.
            enabled = True
            priority = 0 if pid == active_provider else spec.default_priority
            model = (
                str(ai_cfg.get("evaluation_model") or default_model)
                if pid == active_provider
                else default_model
            )
            embed_model = (
                str(ai_cfg.get("embedding_model") or default_embed)
                if pid == active_provider and default_embed
                else default_embed
            )

        resolved.append(
            ResolvedProvider(
                id=pid,
                label=spec.label,
                enabled=enabled,
                has_api_key=bool(api_key),
                priority=priority,
                model=model,
                embedding_model=embed_model,
                base_url=base_url,
                supports_embeddings=spec.supports_embeddings,
                _api_key=api_key,
            )
        )

    resolved.sort(key=lambda p: (p.priority, p.id))
    return resolved


class AIOrchestrator:
    """Centralized multi-provider AI orchestration with fallback, consensus, and usage logging."""

    def __init__(
        self,
        *,
        providers: list[ResolvedProvider],
        strategy: str = "fallback",
        session: AsyncSession | None = None,
        idea_id: UUID | None = None,
        workflow_run_id: UUID | None = None,
    ) -> None:
        self.providers = providers
        self.strategy = strategy
        self.session = session
        self.idea_id = idea_id
        self.workflow_run_id = workflow_run_id
        self.providers_used: list[str] = []

    @classmethod
    async def for_session(
        cls,
        session: AsyncSession,
        *,
        idea_id: UUID | None = None,
        workflow_run_id: UUID | None = None,
    ) -> "AIOrchestrator":
        from app.services.admin_service import get_runtime_ai_settings

        cfg = await get_runtime_ai_settings(session)
        if not cfg.get("ai_enabled", True):
            raise ExternalServiceUnavailableError(
                "AI features are currently disabled by an administrator."
            )
        providers = resolve_providers_from_config(cfg)
        strategy = str(cfg.get("orchestration_strategy") or "fallback")
        return cls(
            providers=providers,
            strategy=strategy,
            session=session,
            idea_id=idea_id,
            workflow_run_id=workflow_run_id,
        )

    def _available_providers(self, *, require_embeddings: bool = False) -> list[ResolvedProvider]:
        avail = [p for p in self.providers if p.is_available]
        if require_embeddings:
            avail = [p for p in avail if p.supports_embeddings]
        return avail

    @staticmethod
    def _strip_json_fences(raw_text: str) -> str:
        import re

        text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        if not text.startswith("{"):
            start_idx = text.find("{")
            end_idx = text.rfind("}")
            if start_idx != -1 and end_idx > start_idx:
                text = text[start_idx : end_idx + 1]
        return text

    async def _record_log(
        self,
        *,
        provider: str,
        model: str,
        operation: str,
        status: str,
        latency_ms: int,
        tokens_used: int | None = None,
        error_message: str | None = None,
    ) -> None:
        if self.session is None:
            return
        try:
            log = AIExecutionLog(
                workflow_run_id=self.workflow_run_id,
                idea_id=self.idea_id,
                provider=provider,
                model=model,
                operation=operation,
                status=status,
                latency_ms=latency_ms,
                tokens_used=tokens_used,
                error_message=error_message,
            )
            self.session.add(log)
            await self.session.flush()
        except Exception as exc:
            logger.warning(
                "Failed to persist AI execution log",
                extra={"extra_fields": {"provider": provider, "error": str(exc)}},
            )

    async def _call_anthropic_json(
        self,
        *,
        provider: ResolvedProvider,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float,
    ) -> tuple[str, int | None]:
        url = f"{provider.base_url.rstrip('/')}/messages"
        headers = {
            "x-api-key": provider._api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": model,
            "max_tokens": 2048,
            "temperature": temperature,
            "system": f"{system_prompt}\nReturn ONLY valid JSON.",
            "messages": [{"role": "user", "content": user_prompt}],
        }
        async with httpx.AsyncClient(timeout=float(settings.OPENAI_TIMEOUT_SECONDS)) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code == 429:
                raise RateLimitError(
                    message="Anthropic rate limit exceeded",
                    response=resp,
                    body=None,
                )
            resp.raise_for_status()
            data = resp.json()
        blocks = data.get("content") or []
        text_parts = [b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
        content = "\n".join(text_parts).strip()
        usage = data.get("usage") or {}
        tokens = None
        if isinstance(usage, dict):
            tokens = (usage.get("input_tokens") or 0) + (usage.get("output_tokens") or 0)
        return content, tokens

    async def _call_openai_compatible_json(
        self,
        *,
        provider: ResolvedProvider,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float,
    ) -> tuple[str, int | None]:
        client = AsyncOpenAI(
            api_key=provider._api_key,
            base_url=provider.base_url,
            timeout=float(settings.OPENAI_TIMEOUT_SECONDS),
        )
        kwargs: dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if provider.id.startswith("nvidia_"):
            kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
        else:
            kwargs["response_format"] = {"type": "json_object"}

        completion = await client.chat.completions.create(**kwargs)
        content = completion.choices[0].message.content if completion.choices else None
        tokens = completion.usage.total_tokens if getattr(completion, "usage", None) else None
        return content or "", tokens

    async def _invoke_provider_json(
        self,
        *,
        provider: ResolvedProvider,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        model_override: str | None,
        temperature: float,
        operation: str,
        is_fallback: bool = False,
    ) -> tuple[T, str]:
        target_model = model_override or provider.model
        start = time.monotonic()
        try:
            if provider.id == "anthropic" and "api.anthropic.com" in provider.base_url:
                raw_content, tokens = await self._call_anthropic_json(
                    provider=provider,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    model=target_model,
                    temperature=temperature,
                )
            else:
                raw_content, tokens = await self._call_openai_compatible_json(
                    provider=provider,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    model=target_model,
                    temperature=temperature,
                )

            if not raw_content:
                raise BadRequestError("AI model returned an empty response.")

            raw_data = json.loads(self._strip_json_fences(raw_content))
            validated = response_model.model_validate(raw_data)
            latency_ms = int((time.monotonic() - start) * 1000)

            await self._record_log(
                provider=provider.id,
                model=target_model,
                operation=operation,
                status="FALLBACK_SUCCESS" if is_fallback else "SUCCESS",
                latency_ms=latency_ms,
                tokens_used=tokens,
            )
            if provider.id not in self.providers_used:
                self.providers_used.append(provider.id)
            return validated, f"{provider.id}:{target_model}"

        except (APITimeoutError, httpx.TimeoutException) as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            await self._record_log(
                provider=provider.id,
                model=target_model,
                operation=operation,
                status="TIMEOUT",
                latency_ms=latency_ms,
                error_message=str(exc),
            )
            raise ExternalServiceUnavailableError(f"{provider.label} timed out") from exc
        except RateLimitError as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            await self._record_log(
                provider=provider.id,
                model=target_model,
                operation=operation,
                status="RATE_LIMITED",
                latency_ms=latency_ms,
                error_message=str(exc),
            )
            raise ExternalServiceUnavailableError(f"{provider.label} rate limit exceeded") from exc
        except (OpenAIError, httpx.HTTPError) as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            await self._record_log(
                provider=provider.id,
                model=target_model,
                operation=operation,
                status="FAILED",
                latency_ms=latency_ms,
                error_message=str(exc),
            )
            raise ExternalServiceUnavailableError(f"{provider.label} request failed") from exc
        except (json.JSONDecodeError, ValidationError, BadRequestError) as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            await self._record_log(
                provider=provider.id,
                model=target_model,
                operation=operation,
                status="VALIDATION_FAILED",
                latency_ms=latency_ms,
                error_message=str(exc),
            )
            raise BadRequestError(
                "AI response failed structured validation and was rejected safely."
            ) from exc

    async def generate_structured_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        model: str | None = None,
        temperature: float = 0.2,
        operation: str = "structured_generation",
    ) -> tuple[T, str]:
        candidates = self._available_providers(require_embeddings=False)
        if not candidates:
            raise ExternalServiceUnavailableError(
                "No enabled AI providers have valid backend API credentials configured."
            )

        # Task-aware routing so specialized models share the workload
        schema_name = response_model.__name__
        if schema_name == "AIEvaluationOutput" or operation == "evaluation":
            preferred_order = {"nvidia_ultra": 0, "nvidia_lightning": 3}
        elif schema_name in {"AIImprovementOutput", "AIDuplicateExplanationOutput"} or operation in {
            "suggestions",
            "duplicate_explanation",
        }:
            preferred_order = {"nvidia_lightning": 0, "nvidia_ultra": 3}
        else:
            preferred_order = {}

        if preferred_order:
            candidates = sorted(
                candidates,
                key=lambda p: (preferred_order.get(p.id, 1), p.priority),
            )

        if self.strategy == "primary_only":
            candidates = candidates[:1]

        # Multi-provider collaborative consensus for evaluations when >=2 providers are available
        if (
            self.strategy == "multi_provider"
            and len(candidates) >= 2
            and response_model.__name__ == "AIEvaluationOutput"
        ):
            results: list[tuple[Any, str]] = []
            last_exc: Exception | None = None
            for idx, provider in enumerate(candidates[:2]):
                try:
                    res = await self._invoke_provider_json(
                        provider=provider,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        response_model=response_model,
                        model_override=model if idx == 0 else None,
                        temperature=temperature,
                        operation=operation,
                        is_fallback=False,
                    )
                    results.append(res)
                except Exception as exc:
                    last_exc = exc
                    logger.warning(
                        "Multi-provider participant failed",
                        extra={"extra_fields": {"provider": provider.id, "error": str(exc)}},
                    )
            if len(results) == 2:
                first, first_model = results[0]
                second, second_model = results[1]
                merged = response_model.model_validate(
                    {
                        "feasibility_score": round((first.feasibility_score + second.feasibility_score) / 2, 2),
                        "business_impact_score": round((first.business_impact_score + second.business_impact_score) / 2, 2),
                        "cost_effort_score": round((first.cost_effort_score + second.cost_effort_score) / 2, 2),
                        "strategic_alignment_score": round((first.strategic_alignment_score + second.strategic_alignment_score) / 2, 2),
                        "summary": f"{first.summary}\n\n[Multi-Provider Consensus ({second_model})]: {second.summary}",
                        "strengths": list(dict.fromkeys([*first.strengths, *second.strengths]))[:6],
                        "risks": list(dict.fromkeys([*first.risks, *second.risks]))[:6],
                        "recommendations": list(dict.fromkeys([*first.recommendations, *second.recommendations]))[:6],
                    }
                )
                return merged, f"{first_model}+{second_model}"
            if len(results) == 1:
                return results[0]
            if last_exc is not None:
                raise last_exc

        last_error: Exception | None = None
        for idx, provider in enumerate(candidates):
            try:
                return await self._invoke_provider_json(
                    provider=provider,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    response_model=response_model,
                    model_override=model if idx == 0 else None,
                    temperature=temperature,
                    operation=operation,
                    is_fallback=idx > 0,
                )
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "AI provider failed, attempting fallback if available",
                    extra={
                        "extra_fields": {
                            "provider": provider.id,
                            "attempt": idx + 1,
                            "total_candidates": len(candidates),
                            "error": str(exc),
                        }
                    },
                )
                if self.strategy == "primary_only":
                    break

        if isinstance(last_error, (BadRequestError, ExternalServiceUnavailableError)):
            raise last_error
        raise ExternalServiceUnavailableError("All enabled AI providers failed.") from last_error

    async def create_embedding(
        self, text: str, *, model: str | None = None
    ) -> tuple[list[float], str]:
        candidates = self._available_providers(require_embeddings=True)
        if not candidates:
            raise ExternalServiceUnavailableError(
                "No enabled AI provider with embedding support is configured on the backend."
            )

        if self.strategy == "primary_only":
            candidates = candidates[:1]

        last_error: Exception | None = None
        for idx, provider in enumerate(candidates):
            target_model = (model if idx == 0 else None) or provider.embedding_model or settings.OPENAI_EMBEDDING_MODEL
            start = time.monotonic()
            try:
                client = AsyncOpenAI(
                    api_key=provider._api_key,
                    base_url=provider.base_url,
                    timeout=float(settings.OPENAI_TIMEOUT_SECONDS),
                )
                embed_kwargs: dict[str, Any] = {
                    "model": target_model,
                    "input": text,
                    "dimensions": settings.OPENAI_EMBEDDING_DIMENSIONS,
                }
                if provider.id == "nvidia_embed":
                    embed_kwargs["extra_body"] = {"input_type": "passage"}

                response = await client.embeddings.create(**embed_kwargs)
                vec = list(response.data[0].embedding)
                if len(vec) != settings.OPENAI_EMBEDDING_DIMENSIONS:
                    raise ValueError(
                        f"Embedding dimension mismatch: expected {settings.OPENAI_EMBEDDING_DIMENSIONS}, got {len(vec)}"
                    )
                latency_ms = int((time.monotonic() - start) * 1000)
                await self._record_log(
                    provider=provider.id,
                    model=target_model,
                    operation="embedding",
                    status="FALLBACK_SUCCESS" if idx > 0 else "SUCCESS",
                    latency_ms=latency_ms,
                )
                if provider.id not in self.providers_used:
                    self.providers_used.append(provider.id)
                return vec, f"{provider.id}:{target_model}"
            except Exception as exc:
                latency_ms = int((time.monotonic() - start) * 1000)
                await self._record_log(
                    provider=provider.id,
                    model=target_model,
                    operation="embedding",
                    status="FAILED",
                    latency_ms=latency_ms,
                    error_message=str(exc),
                )
                last_error = exc

        raise ExternalServiceUnavailableError(
            "Embedding generation failed across all enabled providers."
        ) from last_error

    async def rerank_candidates(
        self, *, query: str, documents: list[str]
    ) -> list[tuple[int, float]] | None:
        """Rerank candidate documents using NVIDIA Nemotron Rerank if configured."""
        api_key = settings.NVIDIA_RERANK_API_KEY.strip()
        if not api_key or len(documents) < 2:
            return None

        url = settings.NVIDIA_RERANK_BASE_URL.strip()
        if not url.endswith("/reranking") and not url.endswith("/ranking"):
            url = f"{url.rstrip('/')}/ranking"

        start = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=float(settings.OPENAI_TIMEOUT_SECONDS)) as client:
                resp = await client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.NVIDIA_RERANK_MODEL,
                        "query": {"text": query},
                        "passages": [{"text": doc} for doc in documents],
                    },
                )
                resp.raise_for_status()
                data = resp.json()

            rankings = data.get("rankings") or []
            parsed = [
                (int(item["index"]), float(item["logit"]))
                for item in rankings
                if "index" in item and "logit" in item
            ]
            usage = data.get("usage") or {}
            tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
            latency_ms = int((time.monotonic() - start) * 1000)
            await self._record_log(
                provider="nvidia_rerank",
                model=settings.NVIDIA_RERANK_MODEL,
                operation="rerank",
                status="SUCCESS",
                latency_ms=latency_ms,
                tokens_used=tokens,
            )
            if "nvidia_rerank" not in self.providers_used:
                self.providers_used.append("nvidia_rerank")
            return parsed or None
        except Exception as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            await self._record_log(
                provider="nvidia_rerank",
                model=settings.NVIDIA_RERANK_MODEL,
                operation="rerank",
                status="FAILED",
                latency_ms=latency_ms,
                error_message=str(exc),
            )
            return None
