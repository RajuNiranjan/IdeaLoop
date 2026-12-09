"""Unit tests for workflow state transitions and implementation milestone progress."""

from uuid import uuid4

import pytest

from app.core.exceptions import AuthorizationError, BadRequestError
from app.schemas.idea import IdeaCreate
from app.schemas.implementation import ImplementationCreate
from app.schemas.milestone import MilestoneCreate, MilestoneUpdate
from app.schemas.workflow import WorkflowDecisionRequest
from app.services.idea_service import IdeaService
from app.services.implementation_service import ImplementationService
from app.services.workflow_service import WorkflowService
from app.utils.enums import IdeaStatus, MilestoneStatus, ProjectStatus


@pytest.mark.asyncio
async def test_workflow_transitions_and_history(db_session, regular_user, admin_user):
    idea_service = IdeaService(db_session)
    workflow_service = WorkflowService(db_session)

    idea = await idea_service.create_idea(
        payload=IdeaCreate(
            title="AI Migration Reviewer",
            description="Static analysis for database migrations to prevent unsafe locks.",
            department="Backend",
            expected_impact="Prevent production DB downtime.",
        ),
        submitter=regular_user,
    )

    # Regular user cannot execute workflow decisions
    with pytest.raises(AuthorizationError):
        await workflow_service.apply_decision(
            idea_id=idea.id,
            payload=WorkflowDecisionRequest(new_status=IdeaStatus.APPROVED),
            actor=regular_user,
        )

    # Invalid direct transition SUBMITTED -> COMPLETED must fail
    with pytest.raises(BadRequestError, match="Invalid workflow transition"):
        await workflow_service.apply_decision(
            idea_id=idea.id,
            payload=WorkflowDecisionRequest(new_status=IdeaStatus.COMPLETED),
            actor=admin_user,
        )

    # REJECTED requires a reason
    with pytest.raises(BadRequestError, match="reason is required"):
        await workflow_service.apply_decision(
            idea_id=idea.id,
            payload=WorkflowDecisionRequest(new_status=IdeaStatus.REJECTED),
            actor=admin_user,
        )

    # Valid path: SUBMITTED -> UNDER_REVIEW -> APPROVED
    await workflow_service.apply_decision(
        idea_id=idea.id,
        payload=WorkflowDecisionRequest(new_status=IdeaStatus.UNDER_REVIEW, reason="Assigned to panel"),
        actor=admin_user,
    )
    await workflow_service.apply_decision(
        idea_id=idea.id,
        payload=WorkflowDecisionRequest(new_status=IdeaStatus.APPROVED, reason="High impact"),
        actor=admin_user,
    )

    history = await workflow_service.get_status_history(idea_id=idea.id)
    assert [h.new_status for h in history] == [
        IdeaStatus.SUBMITTED,
        IdeaStatus.UNDER_REVIEW,
        IdeaStatus.APPROVED,
    ]


@pytest.mark.asyncio
async def test_implementation_requires_approved_idea_and_calculates_progress(
    db_session, regular_user, admin_user
):
    idea_service = IdeaService(db_session)
    workflow_service = WorkflowService(db_session)
    impl_service = ImplementationService(db_session)

    idea = await idea_service.create_idea(
        payload=IdeaCreate(
            title="Automated PII Masking Pipeline",
            description="Mask PII fields automatically when refreshing staging databases.",
            department="Security",
            expected_impact="Full compliance in lower environments.",
        ),
        submitter=regular_user,
    )

    # Cannot create implementation for SUBMITTED idea
    with pytest.raises(BadRequestError, match="Only APPROVED ideas"):
        await impl_service.create_project(
            payload=ImplementationCreate(
                idea_id=idea.id,
                owner_id=admin_user.id,
                title="PII Masking Rollout",
                description="Implement masking pipeline across QA and staging.",
            ),
            actor=admin_user,
        )

    await workflow_service.apply_decision(
        idea_id=idea.id,
        payload=WorkflowDecisionRequest(new_status=IdeaStatus.APPROVED, reason="Approved for Q1"),
        actor=admin_user,
    )

    project = await impl_service.create_project(
        payload=ImplementationCreate(
            idea_id=idea.id,
            owner_id=admin_user.id,
            title="PII Masking Rollout",
            description="Implement masking pipeline across QA and staging.",
        ),
        actor=admin_user,
    )
    assert project.progress_percentage == 0.0

    m1 = await impl_service.create_milestone(
        project_id=project.id,
        payload=MilestoneCreate(title="Schema Discovery", sequence=1),
        actor=admin_user,
    )
    m2 = await impl_service.create_milestone(
        project_id=project.id,
        payload=MilestoneCreate(title="Masking Engine", sequence=2),
        actor=admin_user,
    )

    await impl_service.update_milestone(
        milestone_id=m1.id,
        payload=MilestoneUpdate(status=MilestoneStatus.COMPLETED),
        actor=admin_user,
    )
    proj_mid = await impl_service.get_project(project.id)
    assert proj_mid.progress_percentage == 50.0
    assert proj_mid.status == ProjectStatus.IN_PROGRESS

    await impl_service.update_milestone(
        milestone_id=m2.id,
        payload=MilestoneUpdate(status=MilestoneStatus.COMPLETED),
        actor=admin_user,
    )
    proj_done = await impl_service.get_project(project.id)
    assert proj_done.progress_percentage == 100.0
    assert proj_done.status == ProjectStatus.COMPLETED

    refreshed_idea = await idea_service.get_idea(idea_id=idea.id, actor=admin_user)
    assert refreshed_idea.status == IdeaStatus.COMPLETED
