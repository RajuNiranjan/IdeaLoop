"""FastAPI dependencies for database sessions, authentication, RBAC, and rate limiting."""

from collections import defaultdict, deque
from collections.abc import Callable
import time
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    RateLimitExceededError,
)
from app.core.permissions import Permission, has_permission
from app.core.security import decode_access_token
from app.database.session import get_db_session
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.utils.enums import Role

bearer_scheme = HTTPBearer(auto_error=False)


async def get_db() -> AsyncSession:  # type: ignore[misc]
    async for session in get_db_session():
        yield session


def get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate Bearer JWT access token and return the active authenticated User."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing Bearer access token")

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise AuthenticationError("Invalid subject claim in access token") from exc

    repo = UserRepository(db)
    user = await repo.get_by_id_with_oauth(user_id)
    if user is None:
        raise AuthenticationError("Authenticated user does not exist")
    if not user.is_active:
        raise AuthenticationError("User account is deactivated")

    return user


async def require_authenticated_user(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


def require_role(*allowed_roles: Role) -> Callable[..., User]:
    """Dependency factory enforcing that the current user holds one of the allowed roles."""

    async def _role_dependency(
        current_user: User = Depends(require_authenticated_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise AuthorizationError(
                f"Requires one of roles: {', '.join(r.value for r in allowed_roles)}"
            )
        return current_user

    return _role_dependency


def require_permission(*required_permissions: Permission) -> Callable[..., User]:
    """Dependency factory enforcing centralized RBAC permissions."""

    async def _permission_dependency(
        current_user: User = Depends(require_authenticated_user),
    ) -> User:
        for perm in required_permissions:
            if not has_permission(current_user.role, perm):
                raise AuthorizationError(
                    f"Missing required permission: {perm.value}"
                )
        return current_user

    return _permission_dependency


class SlidingWindowRateLimiter:
    """Thread/async-safe per-key sliding-window rate limiter with bounded memory."""

    def __init__(
        self, max_requests: int, window_seconds: int = 60, max_keys: int = 10_000
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def _evict_stale(self, cutoff: float) -> None:
        stale_keys = [
            k for k, q in self._buckets.items() if not q or q[-1] <= cutoff
        ]
        for k in stale_keys:
            self._buckets.pop(k, None)
        while len(self._buckets) >= self.max_keys:
            oldest_key = next(iter(self._buckets))
            self._buckets.pop(oldest_key, None)

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        if key not in self._buckets and len(self._buckets) >= self.max_keys:
            self._evict_stale(cutoff)
        bucket = self._buckets[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise RateLimitExceededError()
        bucket.append(now)

    def reset(self) -> None:
        self._buckets.clear()


def rate_limit(limiter: SlidingWindowRateLimiter, key_prefix: str) -> Callable[..., None]:
    async def _dependency(request: Request) -> None:
        client_ip = get_client_ip(request)
        limiter.check(f"{key_prefix}:{client_ip}")

    return _dependency
