"""Repeatable seed script for the eight InnovateX 2026 sample ideas."""

import asyncio

from sqlalchemy import select, text

from app.database.session import AsyncSessionLocal
from app.models.idea import Idea
from app.models.idea_status_history import IdeaStatusHistory
from app.models.user import User
from app.utils.datetime import utc_now
from app.utils.enums import IdeaStatus, Role

SAMPLE_IDEAS = [
    {
        "idea_code": "IDEA-001",
        "title": "Automated QA Environment Booking Bot",
        "department": "QA",
        "description": (
            "A Slack bot that lets QA engineers reserve staging servers in 2-hour blocks "
            "and auto-releases them if idle, preventing accidental overwrites during regression runs."
        ),
        "expected_impact": "Saves ~5 hours/week of blocked testing across 4 squads.",
    },
    {
        "idea_code": "IDEA-002",
        "title": "Shared Staging Server Scheduler in Teams",
        "department": "Dev",
        "description": (
            "Build a calendar booking tool inside Microsoft Teams so developers and testers "
            "can lock test environments before deploying branches and avoid clashing."
        ),
        "expected_impact": "Eliminates deployment collisions before release sign-off.",
    },
    {
        "idea_code": "IDEA-003",
        "title": "Smart Staging Lock & Auto-Teardown",
        "department": "DevOps",
        "description": (
            "Integrate CI/CD pipelines with a lightweight lock manager that blocks deployments "
            "to staging if active automated tests are running, and spins down idle containers at night."
        ),
        "expected_impact": "Cuts cloud staging costs by 25% and stops mid-test deployment failures.",
    },
    {
        "idea_code": "IDEA-004",
        "title": "AI-Assisted Database Migration Reviewer",
        "department": "DBA",
        "description": (
            "Scan SQL migration scripts in pull requests to flag missing indexes, "
            "table-locking ALTER statements, and rollback risks before DBA approval."
        ),
        "expected_impact": "Reduces production hotfixes and speeds up PR review turnaround by 40%.",
    },
    {
        "idea_code": "IDEA-005",
        "title": "One-Click Client Holiday & Leave Sync",
        "department": "PMO",
        "description": (
            "Parse outgoing OOO emails and calendar invites to flag mismatches between "
            "internal HRMS leave records and client billing sheets before month-end invoicing."
        ),
        "expected_impact": "Prevents invoice disputes and saves 12 hours/month for Finance.",
    },
    {
        "idea_code": "IDEA-006",
        "title": "Free Coffee Machine on 3rd Floor",
        "department": "Admin",
        "description": (
            "Install an espresso machine near the east wing pantry so people don't have to walk downstairs."
        ),
        "expected_impact": "Better employee mood.",
    },
    {
        "idea_code": "IDEA-007",
        "title": "Automated PII Masking for Lower Environments",
        "department": "DBA",
        "description": (
            "An automated data-sanitization pipeline that masks customer emails, phone numbers, "
            "and PAN/Aadhaar fields whenever production snapshots are cloned to QA."
        ),
        "expected_impact": "100% compliance with data privacy audits and faster QA data refresh.",
    },
    {
        "idea_code": "IDEA-008",
        "title": "App Idea",
        "department": "Dev",
        "description": "We should use AI to write unit tests automatically for old code.",
        "expected_impact": "Faster coding.",
    },
]


async def seed_sample_ideas() -> None:
    async with AsyncSessionLocal() as session:
        # Ensure a deterministic fictional seed submitter exists (RFC 2606 example.com)
        seed_email = "innovatex.seed@example.com"
        legacy_email = "innovatex.seed@idealoop.local"

        legacy_user = (
            await session.execute(select(User).where(User.email == legacy_email))
        ).scalar_one_or_none()
        res = await session.execute(select(User).where(User.email == seed_email))
        seed_user = res.scalar_one_or_none()

        if legacy_user is not None and seed_user is None:
            legacy_user.email = seed_email
            await session.flush()
            seed_user = legacy_user

        if seed_user is None:
            seed_user = User(
                full_name="InnovateX Seed Submitter",
                email=seed_email,
                is_active=True,
                is_verified=True,
                role=Role.USER,
            )
            session.add(seed_user)
            await session.flush()

        inserted = 0
        updated = 0
        for item in SAMPLE_IDEAS:
            existing = (
                await session.execute(
                    select(Idea).where(Idea.idea_code == item["idea_code"])
                )
            ).scalar_one_or_none()
            if existing is not None:
                if existing.submitted_by == seed_user.id:
                    existing.title = item["title"]
                    existing.department = item["department"]
                    existing.description = item["description"]
                    existing.expected_impact = item["expected_impact"]
                    updated += 1
                continue

            idea = Idea(
                idea_code=item["idea_code"],
                title=item["title"],
                department=item["department"],
                description=item["description"],
                expected_impact=item["expected_impact"],
                submitted_by=seed_user.id,
                status=IdeaStatus.SUBMITTED,
                submitted_at=utc_now(),
            )
            session.add(idea)
            await session.flush()

            session.add(
                IdeaStatusHistory(
                    idea_id=idea.id,
                    previous_status=None,
                    new_status=IdeaStatus.SUBMITTED,
                    changed_by=seed_user.id,
                    reason="Seeded InnovateX 2026 sample idea",
                )
            )
            inserted += 1

        # Advance PostgreSQL idea_code_seq past seeded IDEA-008 so new ideas start at IDEA-009+
        await session.execute(
            text(
                "SELECT setval('idea_code_seq', GREATEST((SELECT last_value FROM idea_code_seq), 8), true)"
            )
        )
        await session.commit()
        print(
            f"Seed complete: {inserted} inserted, {updated} synced (total catalog: {len(SAMPLE_IDEAS)})."
        )


if __name__ == "__main__":
    asyncio.run(seed_sample_ideas())
