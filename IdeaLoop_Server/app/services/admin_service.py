"""Application & AI configuration management service (SUPERADMIN only)."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.orchestrator import PROVIDER_SPECS, resolve_providers_from_config
from app.core.exceptions import AuthorizationError, BadRequestError
from app.models.ai_execution_log import AIExecutionLog
from app.models.ai_workflow_run import AIWorkflowRun
from app.models.app_config import AppConfiguration
from app.models.user import User
from app.schemas.admin import (
    AIConfigUpdate,
    AIExecutionLogsOverviewResponse,
    AIProviderItemResponse,
    AIProvidersOverviewResponse,
    AIProvidersUpdateRequest,
    AppConfigUpdate,
    ProviderUsageStats,
    SSOConfigResponse,
    SSOConfigUpdateRequest,
)
from app.services.audit_service import AuditService
from app.utils.enums import AuditAction, Role


async def get_runtime_ai_settings(session: AsyncSession) -> dict[str, Any]:
    """Return effective AI settings from AppConfiguration merged with .env defaults."""
    from app.core.config import settings

    defaults: dict[str, Any] = {
        "ai_enabled": True,
        "auto_ai_on_submit": False,
        "orchestration_strategy": "fallback",
        "active_provider": "gemini" if "generativelanguage.googleapis.com" in settings.OPENAI_BASE_URL else "openai",
        "base_url": settings.OPENAI_BASE_URL,
        "evaluation_model": settings.OPENAI_MODEL,
        "embedding_model": settings.OPENAI_EMBEDDING_MODEL,
        "providers": {},
    }
    res = await session.execute(
        select(AppConfiguration).where(AppConfiguration.key == "ai_settings")
    )
    record = res.scalar_one_or_none()
    if record is not None and isinstance(record.value, dict):
        for key in defaults:
            if key in record.value and record.value[key] is not None:
                defaults[key] = record.value[key]
    return defaults


async def get_runtime_sso_settings(session: AsyncSession) -> dict[str, Any]:
    """Return effective SSO provider toggles from AppConfiguration merged with .env configuration."""
    from app.core.config import settings

    google_enabled = True
    microsoft_enabled = True

    res = await session.execute(
        select(AppConfiguration).where(AppConfiguration.key == "sso_settings")
    )
    record = res.scalar_one_or_none()
    if record is not None and isinstance(record.value, dict):
        if isinstance(record.value.get("google_enabled"), bool):
            google_enabled = record.value["google_enabled"]
        if isinstance(record.value.get("microsoft_enabled"), bool):
            microsoft_enabled = record.value["microsoft_enabled"]

    return {
        "google_enabled": google_enabled,
        "microsoft_enabled": microsoft_enabled,
        "providers": {
            "google": {
                "id": "google",
                "label": "Google",
                "enabled": google_enabled,
                "configured": settings.is_google_oauth_configured,
                "available": google_enabled and settings.is_google_oauth_configured,
            },
            "microsoft": {
                "id": "microsoft",
                "label": "Microsoft",
                "enabled": microsoft_enabled,
                "configured": settings.is_microsoft_oauth_configured,
                "available": microsoft_enabled and settings.is_microsoft_oauth_configured,
            },
        },
    }


async def is_auto_ai_on_submit_enabled(session: AsyncSession) -> bool:
    """Return whether SUPERADMIN enabled automatic AI processing on idea submission."""
    cfg = await get_runtime_ai_settings(session)
    return bool(cfg.get("ai_enabled", True) and cfg.get("auto_ai_on_submit", False))


class AdminConfigService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit_service = AuditService(session)

    async def list_configs(self, actor: User) -> list[AppConfiguration]:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can access system configurations")
        res = await self.session.execute(select(AppConfiguration).order_by(AppConfiguration.key.asc()))
        return list(res.scalars().all())

    async def upsert_config(
        self,
        *,
        key: str,
        payload: AppConfigUpdate,
        actor: User,
        ip_address: str | None = None,
    ) -> AppConfiguration:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can modify system configurations")

        res = await self.session.execute(select(AppConfiguration).where(AppConfiguration.key == key))
        record = res.scalar_one_or_none()
        before = record.value if record else None

        if record is None:
            record = AppConfiguration(
                key=key,
                value=payload.value,
                description=payload.description,
                updated_by=actor.id,
            )
            self.session.add(record)
        else:
            record.value = payload.value
            if payload.description is not None:
                record.description = payload.description
            record.updated_by = actor.id

        await self.session.flush()
        await self.audit_service.log(
            action=AuditAction.CONFIG_UPDATED,
            entity_type="app_configuration",
            entity_id=record.id,
            actor_id=actor.id,
            before_state={"key": key, "value": before},
            after_state={"key": key, "value": payload.value},
            ip_address=ip_address,
        )
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def update_ai_config(
        self,
        *,
        payload: AIConfigUpdate,
        actor: User,
        ip_address: str | None = None,
    ) -> AppConfiguration:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can modify AI configuration settings")

        if payload.weights is not None:
            required_keys = {"feasibility", "business_impact", "cost_effort", "strategic_alignment"}
            if set(payload.weights.keys()) != required_keys:
                raise BadRequestError(
                    f"Weights must contain exact keys: {sorted(required_keys)}"
                )
            if abs(sum(payload.weights.values()) - 1.0) > 1e-6:
                raise BadRequestError("AI evaluation weights must sum to 1.0")

        if (
            payload.similarity_high_threshold is not None
            and payload.similarity_medium_threshold is not None
            and payload.similarity_medium_threshold >= payload.similarity_high_threshold
        ):
            raise BadRequestError(
                "similarity_medium_threshold must be less than similarity_high_threshold"
            )

        res = await self.session.execute(
            select(AppConfiguration).where(AppConfiguration.key == "ai_settings")
        )
        existing = res.scalar_one_or_none()
        merged_value = dict(existing.value) if existing else {}
        for k, v in payload.model_dump(exclude_none=True).items():
            merged_value[k] = v

        return await self.upsert_config(
            key="ai_settings",
            payload=AppConfigUpdate(
                value=merged_value,
                description="Managed AI model, threshold, and weight configuration",
            ),
            actor=actor,
            ip_address=ip_address,
        )

    async def get_ai_providers_overview(self, actor: User) -> AIProvidersOverviewResponse:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can access AI provider configuration")
        cfg = await get_runtime_ai_settings(self.session)
        resolved = resolve_providers_from_config(cfg)
        items = [
            AIProviderItemResponse(
                id=p.id,
                label=p.label,
                description=PROVIDER_SPECS[p.id].description,
                enabled=p.enabled,
                has_api_key=p.has_api_key,
                is_available=p.is_available,
                priority=p.priority,
                model=p.model,
                embedding_model=p.embedding_model,
                supports_embeddings=p.supports_embeddings,
            )
            for p in resolved
        ]
        return AIProvidersOverviewResponse(
            ai_enabled=bool(cfg.get("ai_enabled", True)),
            auto_ai_on_submit=bool(cfg.get("auto_ai_on_submit", False)),
            orchestration_strategy=str(cfg.get("orchestration_strategy") or "fallback"),
            providers=items,
        )

    async def update_ai_providers(
        self,
        *,
        payload: AIProvidersUpdateRequest,
        actor: User,
        ip_address: str | None = None,
    ) -> AIProvidersOverviewResponse:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can modify AI provider configuration")

        res = await self.session.execute(
            select(AppConfiguration).where(AppConfiguration.key == "ai_settings")
        )
        existing = res.scalar_one_or_none()
        merged_value: dict[str, Any] = dict(existing.value) if existing else {}

        if payload.ai_enabled is not None:
            merged_value["ai_enabled"] = payload.ai_enabled
        if payload.auto_ai_on_submit is not None:
            merged_value["auto_ai_on_submit"] = payload.auto_ai_on_submit
        if payload.orchestration_strategy is not None:
            merged_value["orchestration_strategy"] = payload.orchestration_strategy

        if payload.providers is not None:
            existing_providers = dict(merged_value.get("providers") or {})
            for pid, p_update in payload.providers.items():
                if pid not in PROVIDER_SPECS:
                    raise BadRequestError(f"Unsupported AI provider: {pid}")
                current = dict(existing_providers.get(pid) or {})
                for field_name, val in p_update.model_dump(exclude_none=True).items():
                    current[field_name] = val
                existing_providers[pid] = current
            merged_value["providers"] = existing_providers

        await self.upsert_config(
            key="ai_settings",
            payload=AppConfigUpdate(
                value=merged_value,
                description="Managed AI providers, orchestration strategy, and auto-processing settings",
            ),
            actor=actor,
            ip_address=ip_address,
        )
        return await self.get_ai_providers_overview(actor)

    async def get_sso_config(self, actor: User) -> SSOConfigResponse:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can access SSO configuration")
        cfg = await get_runtime_sso_settings(self.session)
        return SSOConfigResponse.model_validate(cfg)

    async def update_sso_config(
        self,
        *,
        payload: SSOConfigUpdateRequest,
        actor: User,
        ip_address: str | None = None,
    ) -> SSOConfigResponse:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can modify SSO configuration")

        res = await self.session.execute(
            select(AppConfiguration).where(AppConfiguration.key == "sso_settings")
        )
        existing = res.scalar_one_or_none()
        merged_value: dict[str, Any] = dict(existing.value) if existing else {
            "google_enabled": True,
            "microsoft_enabled": True,
        }
        if payload.google_enabled is not None:
            merged_value["google_enabled"] = payload.google_enabled
        if payload.microsoft_enabled is not None:
            merged_value["microsoft_enabled"] = payload.microsoft_enabled

        await self.upsert_config(
            key="sso_settings",
            payload=AppConfigUpdate(
                value=merged_value,
                description="Managed Google and Microsoft SSO provider availability",
            ),
            actor=actor,
            ip_address=ip_address,
        )
        return await self.get_sso_config(actor)

    async def list_ai_workflow_runs(
        self,
        *,
        actor: User,
        offset: int,
        limit: int,
    ) -> tuple[list[AIWorkflowRun], int]:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can view AI workflow execution history")
        total_res = await self.session.execute(select(func.count()).select_from(AIWorkflowRun))
        total = int(total_res.scalar_one())
        res = await self.session.execute(
            select(AIWorkflowRun)
            .order_by(AIWorkflowRun.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(res.scalars().all()), total

    async def list_ai_execution_logs(
        self,
        *,
        actor: User,
        offset: int,
        limit: int,
        provider: str | None = None,
    ) -> tuple[AIExecutionLogsOverviewResponse, int]:
        if actor.role != Role.SUPERADMIN:
            raise AuthorizationError("Only SUPERADMIN can view AI provider execution logs")

        stmt = select(AIExecutionLog)
        count_stmt = select(func.count()).select_from(AIExecutionLog)
        if provider:
            stmt = stmt.where(AIExecutionLog.provider == provider)
            count_stmt = count_stmt.where(AIExecutionLog.provider == provider)

        total_res = await self.session.execute(count_stmt)
        total = int(total_res.scalar_one())
        res = await self.session.execute(
            stmt.order_by(AIExecutionLog.created_at.desc()).offset(offset).limit(limit)
        )
        logs = list(res.scalars().all())

        # Aggregate provider-wise usage statistics
        all_logs_res = await self.session.execute(select(AIExecutionLog))
        all_logs = list(all_logs_res.scalars().all())
        stats_map: dict[str, dict[str, Any]] = {}
        for item in all_logs:
            entry = stats_map.setdefault(
                item.provider,
                {
                    "total_calls": 0,
                    "success_calls": 0,
                    "failed_calls": 0,
                    "latencies": [],
                    "total_tokens": 0,
                },
            )
            entry["total_calls"] += 1
            if item.status in {"SUCCESS", "FALLBACK_SUCCESS"}:
                entry["success_calls"] += 1
            else:
                entry["failed_calls"] += 1
            if item.latency_ms is not None:
                entry["latencies"].append(item.latency_ms)
            if item.tokens_used is not None:
                entry["total_tokens"] += item.tokens_used

        usage_stats = [
            ProviderUsageStats(
                provider=prov,
                total_calls=data["total_calls"],
                success_calls=data["success_calls"],
                failed_calls=data["failed_calls"],
                avg_latency_ms=(
                    round(sum(data["latencies"]) / len(data["latencies"]), 1)
                    if data["latencies"]
                    else None
                ),
                total_tokens=data["total_tokens"],
            )
            for prov, data in sorted(stats_map.items())
        ]

        return (
            AIExecutionLogsOverviewResponse(logs=logs, provider_usage=usage_stats),
            total,
        )
