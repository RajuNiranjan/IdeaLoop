"""Shared pytest fixtures for IdeaLoop AI unit, integration, and API tests."""

from collections.abc import AsyncGenerator
from typing import Any
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.dependencies import get_db
from app.core.security import create_access_token
from app.database.base import Base
from app.main import app as fastapi_app
from app.models.oauth_account import OAuthAccount
from app.models.user import User
from app.utils.datetime import utc_now
from app.utils.enums import OAuthProvider, Role


@pytest_asyncio.fixture(scope="function")
async def db_engine():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    session_factory = async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    async with session_factory() as session:
        yield session


@pytest.fixture(autouse=True)
def scheduled_embedding_ids(monkeypatch) -> list:
    """Record ideas queued for background embedding instead of indexing them.

    The real task opens its own session on the configured database, which tests don't use.
    """
    scheduled: list = []

    async def record(idea_id, **_kwargs) -> bool:
        scheduled.append(idea_id)
        return True

    monkeypatch.setattr("app.api.v1.endpoints.ideas.index_idea_embedding", record)
    return scheduled


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[httpx.AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    fastapi_app.dependency_overrides[get_db] = override_get_db
    transport = httpx.ASGITransport(app=fastapi_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    fastapi_app.dependency_overrides.clear()


async def create_test_user(
    session: AsyncSession,
    *,
    email: str,
    full_name: str,
    role: Role = Role.USER,
    is_active: bool = True,
    provider: OAuthProvider = OAuthProvider.GOOGLE,
    provider_subject: str | None = None,
) -> User:
    user = User(
        full_name=full_name,
        email=email,
        is_active=is_active,
        is_verified=True,
        role=role,
        last_login_at=utc_now(),
    )
    session.add(user)
    await session.flush()

    oauth = OAuthAccount(
        user_id=user.id,
        provider=provider,
        provider_subject=provider_subject or f"sub-{uuid4()}",
        provider_email=email,
    )
    session.add(oauth)
    await session.commit()
    await session.refresh(user)
    return user


def auth_headers_for(user: User) -> dict[str, str]:
    token, _ = create_access_token(
        user_id=user.id,
        session_id=uuid4(),
        role=user.role.value,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def regular_user(db_session: AsyncSession) -> User:
    return await create_test_user(
        db_session,
        email="user1@example.com",
        full_name="Regular User",
        role=Role.USER,
    )


@pytest_asyncio.fixture
async def second_user(db_session: AsyncSession) -> User:
    return await create_test_user(
        db_session,
        email="user2@example.com",
        full_name="Second User",
        role=Role.USER,
    )


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> User:
    return await create_test_user(
        db_session,
        email="admin@example.com",
        full_name="Platform Admin",
        role=Role.ADMIN,
    )


@pytest_asyncio.fixture
async def superadmin_user(db_session: AsyncSession) -> User:
    return await create_test_user(
        db_session,
        email="superadmin@example.com",
        full_name="Platform SuperAdmin",
        role=Role.SUPERADMIN,
    )


def mock_openai_eval_json() -> dict[str, Any]:
    return {
        "feasibility_score": 8.0,
        "business_impact_score": 9.0,
        "cost_effort_score": 7.0,
        "strategic_alignment_score": 8.5,
        "feasibility_rationale": "Uses standard CI/CD webhooks and REST APIs.",
        "business_impact_rationale": "Eliminates manual environment conflicts and saves engineering time.",
        "cost_effort_rationale": "Moderate initial build effort with low ongoing maintenance.",
        "strategic_alignment_rationale": "Directly aligns with developer productivity and release reliability.",
        "strengths": ["Clear problem statement", "Immediate workflow relief"],
        "weaknesses": ["Requires chat platform webhook permissions"],
        "risks": ["Stale locks if bot events are dropped"],
        "missing_information": ["Target chat platform SLAs"],
    }
