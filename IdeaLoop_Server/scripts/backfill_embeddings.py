"""Create missing or outdated embeddings for every submitted idea.

Duplicate checks only match ideas that have an embedding. Ideas submitted before
embeddings were stored on submission have none; run this once to index them.

Usage: python -m scripts.backfill_embeddings
"""

import asyncio

from sqlalchemy import select

from app.database.session import AsyncSessionLocal
from app.models.idea import Idea
from app.services.embedding_service import index_idea_embedding
from app.utils.enums import IdeaStatus


async def backfill() -> int:
    async with AsyncSessionLocal() as session:
        res = await session.execute(
            select(Idea.id, Idea.idea_code)
            .where(Idea.is_deleted.is_(False), Idea.status != IdeaStatus.DRAFT)
            .order_by(Idea.idea_code)
        )
        ideas = res.all()

    failed: list[str] = []
    for idea_id, idea_code in ideas:
        if not await index_idea_embedding(idea_id):
            failed.append(idea_code)

    print(f"Indexed {len(ideas) - len(failed)} of {len(ideas)} submitted ideas.")
    if failed:
        print(f"Failed (see the warnings logged above): {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(backfill()))
