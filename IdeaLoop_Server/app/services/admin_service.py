"""Application & AI configuration management service (SUPERADMIN only)."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, BadRequestError
from app.models.app_config import AppConfiguration
from app.models.user import User
from app.schemas.admin import AIConfigUpdate, AppConfigUpdate
from app.services.audit_service import AuditService
from app.utils.enums import AuditAction, Role


async def get_runtime_ai_settings(session: AsyncSession) -> dict[str, Any]:
    """Return effective AI settings from AppConfiguration merged with .env defaults."""
    from app.core.config import settings

    defaults: dict[str, Any] = {
        "ai_enabled": True,
        "auto_ai_on_submit": False,
        "active_provider": "gemini" if "generativelanguage.googleapis.com" in settings.OPENAI_BASE_URL else "openai",
        "base_url": settings.OPENAI_BASE_URL,
        "evaluation_model": settings.OPENAI_MODEL,
        "embedding_model": settings.OPENAI_EMBEDDING_MODEL,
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
