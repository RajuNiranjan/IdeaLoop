"""Integration test for seed data catalog and SUPERADMIN bootstrap logic."""

import pytest
from sqlalchemy import select

from app.models.idea import Idea
from app.models.user import User
from app.utils.enums import Role
from scripts.seed_data import SAMPLE_IDEAS


def test_sample_ideas_catalog_completeness():
    codes = [item["idea_code"] for item in SAMPLE_IDEAS]
    assert codes == [
        "IDEA-001",
        "IDEA-002",
        "IDEA-003",
        "IDEA-004",
        "IDEA-005",
        "IDEA-006",
        "IDEA-007",
        "IDEA-008",
    ]
    for item in SAMPLE_IDEAS:
        assert len(item["title"]) >= 5
        assert len(item["description"]) >= 20
        assert len(item["expected_impact"]) >= 10
        assert item["department"]


@pytest.mark.asyncio
async def test_seed_and_superadmin_scripts_against_session(db_session, monkeypatch):
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def fake_session_cm():
        yield db_session

    monkeypatch.setattr("scripts.seed_data.AsyncSessionLocal", fake_session_cm)
    monkeypatch.setattr("scripts.create_superadmin.AsyncSessionLocal", fake_session_cm)

    # Note: PostgreSQL setval isn't present in SQLite, so patch execute for setval only on SQLite
    orig_execute = db_session.execute

    async def safe_execute(stmt, *args, **kwargs):
        if "setval" in str(stmt):
            return None
        return await orig_execute(stmt, *args, **kwargs)

    monkeypatch.setattr(db_session, "execute", safe_execute)

    from scripts.create_superadmin import create_or_promote_superadmin
    from scripts.seed_data import seed_sample_ideas

    await seed_sample_ideas()
    ideas = list((await db_session.execute(select(Idea))).scalars().all())
    assert len(ideas) == 8

    # Idempotent re-run does not duplicate
    await seed_sample_ideas()
    ideas_again = list((await db_session.execute(select(Idea))).scalars().all())
    assert len(ideas_again) == 8

    # Explicit superadmin bootstrap
    await create_or_promote_superadmin(
        email="lead.superadmin@example.com",
        full_name="Lead SuperAdmin",
    )
    sa = (
        await db_session.execute(
            select(User).where(User.email == "lead.superadmin@example.com")
        )
    ).scalar_one()
    assert sa.role == Role.SUPERADMIN
