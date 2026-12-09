"""Aggregate API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    auth,
    comments,
    dashboard,
    duplicates,
    evaluations,
    ideas,
    impacts,
    implementations,
    milestones,
    notifications,
    reviews,
    suggestions,
    users,
    workflows,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(ideas.router)
api_router.include_router(evaluations.router)
api_router.include_router(duplicates.router)
api_router.include_router(suggestions.router)
api_router.include_router(comments.router)
api_router.include_router(reviews.router)
api_router.include_router(workflows.router)
api_router.include_router(implementations.router)
api_router.include_router(milestones.router)
api_router.include_router(impacts.router)
api_router.include_router(dashboard.router)
api_router.include_router(notifications.router)
api_router.include_router(admin.router)
