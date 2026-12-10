"""Duplicate detection and idea relationship schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.utils.enums import IdeaStatus, RelationshipType


class IdeaRelationshipCreate(BaseModel):
    target_idea_id: UUID
    relationship_type: RelationshipType = RelationshipType.RELATED
    explanation: str | None = Field(default=None, max_length=2000)


class IdeaMergeRequest(BaseModel):
    target_idea_id: UUID
    reason: str = Field(..., min_length=5, max_length=1000)


class RelatedIdeaBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idea_code: str
    title: str
    department: str
    status: IdeaStatus


class IdeaRelationshipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_idea_id: UUID
    target_idea_id: UUID
    relationship_type: RelationshipType
    similarity_score: float | None
    explanation: str | None
    created_by: UUID | None
    created_at: datetime
    target_idea: RelatedIdeaBrief | None = None
    source_idea: RelatedIdeaBrief | None = None


class SimilarIdeaMatch(BaseModel):
    idea_id: UUID
    idea_code: str
    title: str
    department: str
    status: IdeaStatus
    similarity_score: float
    classification: str
    overlap_explanation: str | None = None
    # False when the match is an idea the requester may not open; its title and
    # content are withheld and the client should not link to it.
    can_view: bool = True


class DuplicateDetectionResponse(BaseModel):
    idea_id: UUID
    matches: list[SimilarIdeaMatch] = Field(default_factory=list)
    existing_relationships: list[IdeaRelationshipResponse] = Field(default_factory=list)


class PreSubmitDuplicateCheckRequest(BaseModel):
    title: str = Field(..., min_length=5, max_length=255)
    description: str = Field(..., min_length=20, max_length=10000)
    department: str | None = Field(default=None, max_length=120)
    expected_impact: str | None = Field(default=None, max_length=5000)


class PreSubmitDuplicateCheckResponse(BaseModel):
    matches: list[SimilarIdeaMatch] = Field(default_factory=list)
    has_potential_duplicates: bool = False
