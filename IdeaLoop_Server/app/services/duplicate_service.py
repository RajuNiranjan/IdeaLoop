"""Semantic duplicate and overlap detection + idea relationship & merge service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import OpenAIClientWrapper
from app.ai.duplicate_engine import DuplicateEngine
from app.core.config import settings
from app.core.exceptions import (
    AuthorizationError,
    BadRequestError,
    ConflictError,
    ExternalServiceUnavailableError,
    NotFoundError,
)
from app.models.idea import Idea
from app.models.idea_relationship import IdeaRelationship
from app.models.idea_status_history import IdeaStatusHistory
from app.models.user import User
from app.repositories.idea_repository import IdeaRepository
from app.schemas.duplicate import (
    DuplicateDetectionResponse,
    IdeaMergeRequest,
    IdeaRelationshipCreate,
    IdeaRelationshipResponse,
    PreSubmitDuplicateCheckRequest,
    PreSubmitDuplicateCheckResponse,
    SimilarIdeaMatch,
)
from app.services.audit_service import AuditService
from app.services.embedding_service import EmbeddingService
from app.services.idea_service import IdeaService
from app.services.notification_service import NotificationService
from app.utils.enums import (
    AuditAction,
    IdeaStatus,
    NotificationType,
    RelationshipType,
    Role,
)


class DuplicateService:
    def __init__(
        self,
        session: AsyncSession,
        ai_client: OpenAIClientWrapper | None = None,
    ) -> None:
        self.session = session
        self.idea_repo = IdeaRepository(session)
        self._custom_ai_client = ai_client
        self.embedding_service = EmbeddingService(session, ai_client)
        self.duplicate_engine = DuplicateEngine(ai_client or OpenAIClientWrapper())
        self.audit_service = AuditService(session)
        self.notification_service = NotificationService(session)

    @staticmethod
    def classify_similarity(score: float) -> str:
        if score >= settings.SIMILARITY_HIGH_THRESHOLD:
            return "POTENTIAL_DUPLICATE"
        if score >= settings.SIMILARITY_MEDIUM_THRESHOLD:
            return "OVERLAPPING"
        return "UNRELATED"

    async def check_pre_submit_duplicates(
        self,
        *,
        payload: PreSubmitDuplicateCheckRequest,
        actor: User,
    ) -> PreSubmitDuplicateCheckResponse:
        """Check for similar or overlapping ideas before an idea is saved/submitted."""
        text = (
            f"Title: {payload.title}\n"
            f"Department: {payload.department or ''}\n"
            f"Description: {payload.description}\n"
            f"Expected Impact: {payload.expected_impact or ''}"
        )
        # Let an unavailable embedding provider surface as an error: returning an empty
        # result here would tell the user "no duplicates found" when nothing was checked.
        ai_client = self._custom_ai_client or await OpenAIClientWrapper.for_session(self.session)
        query_embedding, _model = await ai_client.create_embedding(text)

        # Search every submitted idea, not only the ones this user may open: the check
        # exists to catch overlap with colleagues' ideas. Matches the user cannot open
        # are returned below without their title or content.
        similar_rows = await self.idea_repo.find_similar_ideas(
            source_idea_id=None,
            query_embedding=query_embedding,
            limit=5,
            min_similarity=settings.SIMILARITY_MEDIUM_THRESHOLD,
        )

        if len(similar_rows) >= 2 and hasattr(ai_client, "rerank_candidates"):
            reranked = await ai_client.rerank_candidates(
                query=text,
                documents=[f"{c.title}\n{c.description}" for c, _ in similar_rows],
            )
            if reranked:
                similar_rows = [similar_rows[idx] for idx, _ in reranked if 0 <= idx < len(similar_rows)]

        matches: list[SimilarIdeaMatch] = []
        for candidate, score in similar_rows:
            classification = self.classify_similarity(score)
            if classification == "UNRELATED":
                continue

            if not IdeaService._can_view_idea(candidate, actor):
                closeness = (
                    "a very similar" if classification == "POTENTIAL_DUPLICATE" else "a related"
                )
                matches.append(
                    SimilarIdeaMatch(
                        idea_id=candidate.id,
                        idea_code=candidate.idea_code,
                        title="Idea not shared with you",
                        department=candidate.department,
                        status=candidate.status,
                        similarity_score=round(score, 4),
                        classification=classification,
                        overlap_explanation=(
                            f"A colleague has already submitted {closeness} idea "
                            f"({candidate.idea_code}). Its details are private, but reviewers "
                            "can compare the two. Consider mentioning it in your submission."
                        ),
                        can_view=False,
                    )
                )
                continue

            explanation: str | None = None
            try:
                ai_expl = await DuplicateEngine(ai_client).explain_overlap(
                    source_title=payload.title,
                    source_department=payload.department or "General",
                    source_description=payload.description,
                    source_impact=payload.expected_impact or "",
                    candidate_title=candidate.title,
                    candidate_department=candidate.department,
                    candidate_description=candidate.description,
                    candidate_impact=candidate.expected_impact,
                    similarity_score=score,
                )
                explanation = ai_expl.overlap_summary
            except (ExternalServiceUnavailableError, BadRequestError):
                explanation = (
                    f"Semantic similarity {score * 100:.1f}% detected with "
                    f"{candidate.idea_code}: {candidate.title}."
                )

            matches.append(
                SimilarIdeaMatch(
                    idea_id=candidate.id,
                    idea_code=candidate.idea_code,
                    title=candidate.title,
                    department=candidate.department,
                    status=candidate.status,
                    similarity_score=round(score, 4),
                    classification=classification,
                    overlap_explanation=explanation,
                )
            )

        return PreSubmitDuplicateCheckResponse(
            matches=matches,
            has_potential_duplicates=any(
                m.classification == "POTENTIAL_DUPLICATE" for m in matches
            ),
        )

    async def detect_duplicates(
        self,
        *,
        idea_id: UUID,
        actor: User,
        refresh_matches: bool = True,
        ip_address: str | None = None,
    ) -> DuplicateDetectionResponse:
        idea = await self.idea_repo.get_by_id_detailed(idea_id)
        if idea is None:
            raise NotFoundError("Idea not found")

        matches: list[SimilarIdeaMatch] = []
        embedding_record = await self.idea_repo.get_embedding(idea.id)

        if refresh_matches and (embedding_record is None or settings.is_openai_configured):
            try:
                embedding_record = await self.embedding_service.ensure_idea_embedding(idea)
            except ExternalServiceUnavailableError:
                # If OpenAI is not configured yet, return existing stored relationships gracefully
                embedding_record = await self.idea_repo.get_embedding(idea.id)

        if embedding_record is not None:
            similar_rows = await self.idea_repo.find_similar_ideas(
                source_idea_id=idea.id,
                query_embedding=list(embedding_record.embedding),
                limit=5,
                min_similarity=settings.SIMILARITY_MEDIUM_THRESHOLD,
            )
            if len(similar_rows) >= 2:
                try:
                    rerank_client = self._custom_ai_client or await OpenAIClientWrapper.for_session(self.session)
                    if hasattr(rerank_client, "rerank_candidates"):
                        reranked = await rerank_client.rerank_candidates(
                            query=f"{idea.title}\n{idea.description}",
                            documents=[f"{c.title}\n{c.description}" for c, _ in similar_rows],
                        )
                        if reranked:
                            similar_rows = [
                                similar_rows[idx] for idx, _ in reranked if 0 <= idx < len(similar_rows)
                            ]
                except ExternalServiceUnavailableError:
                    pass

            for candidate, score in similar_rows:
                classification = self.classify_similarity(score)
                if classification == "UNRELATED":
                    continue

                rel_type = (
                    RelationshipType.POTENTIAL_DUPLICATE
                    if classification == "POTENTIAL_DUPLICATE"
                    else RelationshipType.OVERLAPPING
                )

                existing_rel = await self.idea_repo.get_relationship_pair(
                    idea.id, candidate.id, rel_type
                ) or await self.idea_repo.get_relationship_pair(
                    candidate.id, idea.id, rel_type
                )
                if existing_rel is None:
                    alt_type = (
                        RelationshipType.OVERLAPPING
                        if rel_type == RelationshipType.POTENTIAL_DUPLICATE
                        else RelationshipType.POTENTIAL_DUPLICATE
                    )
                    existing_rel = await self.idea_repo.get_relationship_pair(
                        idea.id, candidate.id, alt_type
                    ) or await self.idea_repo.get_relationship_pair(
                        candidate.id, idea.id, alt_type
                    )
                    if existing_rel is not None:
                        existing_rel.relationship_type = rel_type
                        existing_rel.similarity_score = round(score, 4)
                explanation = existing_rel.explanation if existing_rel else None

                if explanation is None and settings.is_openai_configured:
                    try:
                        ai_client = self._custom_ai_client or await OpenAIClientWrapper.for_session(self.session)
                        ai_expl = await DuplicateEngine(ai_client).explain_overlap(
                            source_title=idea.title,
                            source_department=idea.department,
                            source_description=idea.description,
                            source_impact=idea.expected_impact,
                            candidate_title=candidate.title,
                            candidate_department=candidate.department,
                            candidate_description=candidate.description,
                            candidate_impact=candidate.expected_impact,
                            similarity_score=score,
                        )
                        explanation = ai_expl.overlap_summary
                    except (ExternalServiceUnavailableError, BadRequestError):
                        explanation = (
                            f"Semantic similarity {score:.2f} detected between "
                            f"'{idea.idea_code}' and '{candidate.idea_code}'."
                        )

                if existing_rel is None:
                    new_rel = IdeaRelationship(
                        source_idea_id=idea.id,
                        target_idea_id=candidate.id,
                        relationship_type=rel_type,
                        similarity_score=round(score, 4),
                        explanation=explanation,
                        created_by=actor.id,
                    )
                    await self.idea_repo.add_relationship(new_rel)
                    if rel_type == RelationshipType.POTENTIAL_DUPLICATE:
                        await self.notification_service.notify_user(
                            user_id=idea.submitted_by,
                            title=f"Potential duplicate detected for {idea.idea_code}",
                            message=f"{idea.idea_code} is semantically similar to {candidate.idea_code}: {candidate.title}",
                            notification_type=NotificationType.DUPLICATE_DETECTED,
                            reference_type="idea",
                            reference_id=idea.id,
                        )

                matches.append(
                    SimilarIdeaMatch(
                        idea_id=candidate.id,
                        idea_code=candidate.idea_code,
                        title=candidate.title,
                        department=candidate.department,
                        status=candidate.status,
                        similarity_score=round(score, 4),
                        classification=classification,
                        overlap_explanation=explanation,
                    )
                )

            await self.session.commit()

        relationships = await self.idea_repo.get_relationships_for_idea(idea.id)
        return DuplicateDetectionResponse(
            idea_id=idea.id,
            matches=matches,
            existing_relationships=[
                IdeaRelationshipResponse.model_validate(r) for r in relationships
            ],
        )

    async def create_relationship(
        self,
        *,
        source_idea_id: UUID,
        payload: IdeaRelationshipCreate,
        actor: User,
        ip_address: str | None = None,
    ) -> IdeaRelationship:
        if source_idea_id == payload.target_idea_id:
            raise BadRequestError("An idea cannot be related to itself")

        source = await self.idea_repo.get_by_id_detailed(source_idea_id)
        target = await self.idea_repo.get_by_id_detailed(payload.target_idea_id)
        if source is None or target is None:
            raise NotFoundError("Source or target idea not found")

        # Marking as DUPLICATE_OF or MERGED_INTO requires ADMIN/SUPERADMIN
        if payload.relationship_type in {
            RelationshipType.DUPLICATE_OF,
            RelationshipType.MERGED_INTO,
        } and actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError(
                "Only administrators can mark ideas as duplicates or merged"
            )

        existing = await self.idea_repo.get_relationship_pair(
            source_idea_id, payload.target_idea_id, payload.relationship_type
        )
        if existing is not None:
            raise ConflictError("This relationship already exists between the two ideas")

        rel = IdeaRelationship(
            source_idea_id=source_idea_id,
            target_idea_id=payload.target_idea_id,
            relationship_type=payload.relationship_type,
            explanation=payload.explanation,
            created_by=actor.id,
        )
        created = await self.idea_repo.add_relationship(rel)
        await self.audit_service.log(
            action=AuditAction.IDEA_RELATIONSHIP_CREATED,
            entity_type="idea_relationship",
            entity_id=created.id,
            actor_id=actor.id,
            after_state={
                "source_idea_id": str(source_idea_id),
                "target_idea_id": str(payload.target_idea_id),
                "relationship_type": payload.relationship_type.value,
            },
            ip_address=ip_address,
        )
        await self.session.commit()
        return created

    async def delete_relationship(
        self,
        *,
        idea_id: UUID,
        relationship_id: UUID,
        actor: User,
        ip_address: str | None = None,
    ) -> None:
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can delete idea relationships")

        rel = await self.idea_repo.get_relationship_by_id(relationship_id)
        if rel is None or (rel.source_idea_id != idea_id and rel.target_idea_id != idea_id):
            raise NotFoundError("Idea relationship not found")

        await self.audit_service.log(
            action=AuditAction.IDEA_RELATIONSHIP_DELETED,
            entity_type="idea_relationship",
            entity_id=rel.id,
            actor_id=actor.id,
            before_state={
                "source_idea_id": str(rel.source_idea_id),
                "target_idea_id": str(rel.target_idea_id),
                "relationship_type": rel.relationship_type.value,
            },
            ip_address=ip_address,
        )
        await self.idea_repo.delete_relationship(rel)
        await self.session.commit()

    async def merge_ideas(
        self,
        *,
        source_idea_id: UUID,
        payload: IdeaMergeRequest,
        actor: User,
        ip_address: str | None = None,
    ) -> IdeaRelationship:
        """Merge source idea into target idea while preserving original submissions and audit trail."""
        if actor.role not in {Role.ADMIN, Role.SUPERADMIN}:
            raise AuthorizationError("Only administrators can merge ideas")
        if source_idea_id == payload.target_idea_id:
            raise BadRequestError("Cannot merge an idea into itself")

        source = await self.idea_repo.get_by_id_detailed(source_idea_id)
        target = await self.idea_repo.get_by_id_detailed(payload.target_idea_id)
        if source is None or target is None:
            raise NotFoundError("Source or target idea not found")

        existing = await self.idea_repo.get_relationship_pair(
            source_idea_id, payload.target_idea_id, RelationshipType.MERGED_INTO
        )
        if existing is not None:
            raise ConflictError("Source idea has already been merged into target idea")

        rel = IdeaRelationship(
            source_idea_id=source_idea_id,
            target_idea_id=payload.target_idea_id,
            relationship_type=RelationshipType.MERGED_INTO,
            explanation=payload.reason,
            created_by=actor.id,
        )
        created = await self.idea_repo.add_relationship(rel)

        # Transition source idea to PARKED if not already terminal (never silently delete!)
        if source.status not in {IdeaStatus.COMPLETED, IdeaStatus.REJECTED, IdeaStatus.PARKED}:
            prev = source.status
            source.status = IdeaStatus.PARKED
            self.session.add(
                IdeaStatusHistory(
                    idea_id=source.id,
                    previous_status=prev,
                    new_status=IdeaStatus.PARKED,
                    changed_by=actor.id,
                    reason=f"Merged into {target.idea_code}: {payload.reason}",
                )
            )

        await self.audit_service.log(
            action=AuditAction.IDEA_MERGED,
            entity_type="idea",
            entity_id=source.id,
            actor_id=actor.id,
            after_state={
                "merged_into": str(target.id),
                "target_code": target.idea_code,
                "reason": payload.reason,
            },
            ip_address=ip_address,
        )
        await self.notification_service.notify_user(
            user_id=source.submitted_by,
            title=f"{source.idea_code} merged with {target.idea_code}",
            message=f"Your idea '{source.title}' was linked/merged with {target.idea_code}: {payload.reason}",
            notification_type=NotificationType.STATUS_CHANGED,
            reference_type="idea",
            reference_id=source.id,
        )
        await self.session.commit()
        return created
