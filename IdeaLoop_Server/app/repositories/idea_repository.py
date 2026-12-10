"""Idea repository including sequence-safe idea codes, search, and relationship queries."""

from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.idea import Idea, idea_code_seq
from app.models.idea_embedding import IdeaEmbedding
from app.models.idea_relationship import IdeaRelationship
from app.repositories.base import BaseRepository
from app.utils.enums import IdeaStatus, RelationshipType


class IdeaRepository(BaseRepository[Idea]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Idea, session)

    async def generate_next_idea_code(self) -> str:
        """Generate a transaction-safe IDEA-001 style code using PostgreSQL sequence."""
        bind = self.session.get_bind()
        if bind is not None and bind.dialect.name == "postgresql":
            seq_val = await self.session.execute(idea_code_seq.next_value())
            next_num = int(seq_val.scalar_one())
            return f"IDEA-{next_num:03d}"

        # Portable fallback for non-PostgreSQL test engines (e.g. SQLite)
        count_res = await self.session.execute(select(func.count()).select_from(Idea))
        next_num = int(count_res.scalar_one()) + 1
        while await self.session.execute(
            select(Idea.id).where(Idea.idea_code == f"IDEA-{next_num:03d}")
        ) and (
            (
                await self.session.execute(
                    select(Idea.id).where(Idea.idea_code == f"IDEA-{next_num:03d}")
                )
            ).scalar_one_or_none()
            is not None
        ):
            next_num += 1
        return f"IDEA-{next_num:03d}"

    async def get_by_id_detailed(
        self, idea_id: UUID, *, include_deleted: bool = False
    ) -> Idea | None:
        stmt = (
            select(Idea)
            .options(
                selectinload(Idea.submitter),
                selectinload(Idea.assigned_reviewer),
                selectinload(Idea.ai_workflow_runs),
                selectinload(Idea.implementation_project),
            )
            .where(Idea.id == idea_id)
        )
        if not include_deleted:
            stmt = stmt.where(Idea.is_deleted.is_(False))
        stmt = stmt.execution_options(populate_existing=True)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_code(self, idea_code: str) -> Idea | None:
        stmt = select(Idea).where(
            Idea.idea_code == idea_code,
            Idea.is_deleted.is_(False),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_ideas(
        self,
        *,
        offset: int,
        limit: int,
        status: IdeaStatus | None = None,
        department: str | None = None,
        submitted_by: UUID | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        restrict_to_user_id: UUID | None = None,
        drafts_only: bool = False,
        viewer_user_id: UUID | None = None,
        viewer_role: str | None = None,
        viewer_is_admin: bool = False,
    ) -> tuple[list[Idea], int]:
        stmt = select(Idea).options(
            selectinload(Idea.submitter),
            selectinload(Idea.ai_workflow_runs),
        )
        count_stmt = select(func.count()).select_from(Idea)

        filters = [Idea.is_deleted.is_(False)]
        if drafts_only:
            filters.append(Idea.status == IdeaStatus.DRAFT)
            if viewer_user_id is not None:
                filters.append(Idea.submitted_by == viewer_user_id)
        else:
            filters.append(Idea.status != IdeaStatus.DRAFT)
            if viewer_role == "SUPERADMIN" or (viewer_role is None and viewer_is_admin):
                pass  # SUPERADMIN sees all non-draft submitted ideas
            elif viewer_role == "ADMIN" and viewer_user_id is not None:
                filters.append(
                    or_(
                        Idea.submitted_by == viewer_user_id,
                        Idea.assigned_reviewer_id == viewer_user_id,
                        Idea.is_shared.is_(True),
                    )
                )
            elif viewer_user_id is not None:
                filters.append(
                    or_(
                        Idea.submitted_by == viewer_user_id,
                        Idea.is_shared.is_(True),
                    )
                )

        if restrict_to_user_id is not None:
            filters.append(Idea.submitted_by == restrict_to_user_id)
        if status is not None:
            filters.append(Idea.status == status)
        if department:
            filters.append(func.lower(Idea.department) == department.strip().lower())
        if submitted_by is not None:
            filters.append(Idea.submitted_by == submitted_by)
        if search:
            escaped = (
                search.strip()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            pattern = f"%{escaped}%"
            filters.append(
                or_(
                    Idea.title.ilike(pattern, escape="\\"),
                    Idea.description.ilike(pattern, escape="\\"),
                    Idea.idea_code.ilike(pattern, escape="\\"),
                )
            )

        stmt = stmt.where(*filters)
        count_stmt = count_stmt.where(*filters)

        total_res = await self.session.execute(count_stmt)
        total = int(total_res.scalar_one())

        if sort_by == "score":
            order_col = Idea.latest_overall_score
            if sort_order == "asc":
                stmt = stmt.order_by(order_col.asc().nulls_last(), Idea.created_at.desc())
            else:
                stmt = stmt.order_by(order_col.desc().nulls_last(), Idea.created_at.desc())
        elif sort_by == "title":
            order_col = func.lower(Idea.title)
            stmt = stmt.order_by(
                order_col.asc() if sort_order == "asc" else order_col.desc(),
                Idea.created_at.desc(),
            )
        elif sort_by == "department":
            order_col = func.lower(Idea.department)
            stmt = stmt.order_by(
                order_col.asc() if sort_order == "asc" else order_col.desc(),
                Idea.created_at.desc(),
            )
        elif sort_by == "status":
            order_col = Idea.status
            stmt = stmt.order_by(
                order_col.asc() if sort_order == "asc" else order_col.desc(),
                Idea.created_at.desc(),
            )
        elif sort_by == "submitted_at":
            order_col = Idea.submitted_at
            if sort_order == "asc":
                stmt = stmt.order_by(order_col.asc().nulls_last(), Idea.created_at.desc())
            else:
                stmt = stmt.order_by(order_col.desc().nulls_last(), Idea.created_at.desc())
        else:
            order_col = Idea.created_at
            stmt = stmt.order_by(
                order_col.asc() if sort_order == "asc" else order_col.desc()
            )

        stmt = stmt.offset(offset).limit(limit)
        res = await self.session.execute(stmt)
        return list(res.scalars().all()), total

    async def get_embedding(self, idea_id: UUID) -> IdeaEmbedding | None:
        stmt = select(IdeaEmbedding).where(IdeaEmbedding.idea_id == idea_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert_embedding(
        self,
        *,
        idea_id: UUID,
        embedding: list[float],
        content_hash: str,
        embedding_model: str,
    ) -> IdeaEmbedding:
        existing = await self.get_embedding(idea_id)
        if existing is not None:
            existing.embedding = embedding
            existing.content_hash = content_hash
            existing.embedding_model = embedding_model
            await self.session.flush()
            return existing

        record = IdeaEmbedding(
            idea_id=idea_id,
            embedding=embedding,
            content_hash=content_hash,
            embedding_model=embedding_model,
        )
        self.session.add(record)
        await self.session.flush()
        return record

    async def find_similar_ideas(
        self,
        *,
        source_idea_id: UUID | None = None,
        query_embedding: list[float],
        limit: int = 5,
        min_similarity: float = 0.5,
        viewer_user_id: UUID | None = None,
        viewer_is_admin: bool = True,
    ) -> list[tuple[Idea, float]]:
        """Query pgvector using cosine distance and return (Idea, similarity_score)."""
        base_filters = [
            Idea.is_deleted.is_(False),
            Idea.status != IdeaStatus.DRAFT,
        ]
        if source_idea_id is not None:
            base_filters.append(Idea.id != source_idea_id)
        if not viewer_is_admin and viewer_user_id is not None:
            base_filters.append(
                or_(
                    Idea.submitted_by == viewer_user_id,
                    Idea.is_shared.is_(True),
                )
            )

        bind = self.session.get_bind()
        if bind is not None and bind.dialect.name == "postgresql":
            distance_expr = IdeaEmbedding.embedding.cosine_distance(query_embedding)
            similarity_expr = (1.0 - distance_expr).label("similarity")

            stmt = (
                select(Idea, similarity_expr)
                .join(IdeaEmbedding, IdeaEmbedding.idea_id == Idea.id)
                .options(selectinload(Idea.implementation_project))
                .where(
                    *base_filters,
                    (1.0 - distance_expr) >= min_similarity,
                )
                .order_by(distance_expr.asc())
                .limit(limit)
            )
            res = await self.session.execute(stmt)
            return [(row[0], float(row[1])) for row in res.all()]

        # Portable cosine similarity fallback for SQLite test runs
        import math

        stmt = (
            select(Idea, IdeaEmbedding.embedding)
            .join(IdeaEmbedding, IdeaEmbedding.idea_id == Idea.id)
            .options(selectinload(Idea.implementation_project))
            .where(*base_filters)
        )
        rows = (await self.session.execute(stmt)).all()
        q_norm = math.sqrt(sum(x * x for x in query_embedding)) or 1.0
        scored: list[tuple[Idea, float]] = []
        for idea_obj, vec in rows:
            vec_list = list(vec)
            v_norm = math.sqrt(sum(x * x for x in vec_list)) or 1.0
            sim = sum(a * b for a, b in zip(query_embedding, vec_list)) / (q_norm * v_norm)
            if sim >= min_similarity:
                scored.append((idea_obj, float(sim)))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:limit]

    async def get_relationships_for_idea(self, idea_id: UUID) -> list[IdeaRelationship]:
        stmt = (
            select(IdeaRelationship)
            .options(
                selectinload(IdeaRelationship.source_idea),
                selectinload(IdeaRelationship.target_idea),
            )
            .where(
                or_(
                    IdeaRelationship.source_idea_id == idea_id,
                    IdeaRelationship.target_idea_id == idea_id,
                )
            )
            .order_by(IdeaRelationship.created_at.desc())
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def get_relationship_by_id(self, relationship_id: UUID) -> IdeaRelationship | None:
        stmt = select(IdeaRelationship).where(IdeaRelationship.id == relationship_id)
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_relationship_pair(
        self,
        source_idea_id: UUID,
        target_idea_id: UUID,
        relationship_type: RelationshipType,
    ) -> IdeaRelationship | None:
        stmt = select(IdeaRelationship).where(
            IdeaRelationship.source_idea_id == source_idea_id,
            IdeaRelationship.target_idea_id == target_idea_id,
            IdeaRelationship.relationship_type == relationship_type,
        )
        res = await self.session.execute(stmt)
        return res.scalar_one_or_none()

    async def add_relationship(self, rel: IdeaRelationship) -> IdeaRelationship:
        self.session.add(rel)
        await self.session.flush()
        stmt = (
            select(IdeaRelationship)
            .options(
                selectinload(IdeaRelationship.source_idea),
                selectinload(IdeaRelationship.target_idea),
            )
            .where(IdeaRelationship.id == rel.id)
        )
        res = await self.session.execute(stmt)
        return res.scalar_one()

    async def delete_relationship(self, rel: IdeaRelationship) -> None:
        await self.session.delete(rel)
        await self.session.flush()
