"""Explicit CLI command to create or promote an initial SUPERADMIN account safely."""

import argparse
import asyncio

from sqlalchemy import func, select

from app.core.config import settings
from app.database.session import AsyncSessionLocal
from app.models.audit_log import AuditLog
from app.models.user import User
from app.utils.enums import AuditAction, Role


async def create_or_promote_superadmin(*, email: str, full_name: str) -> None:
    normalized_email = email.strip().lower()
    if not normalized_email:
        raise ValueError("A valid email address is required to create a SUPERADMIN.")

    async with AsyncSessionLocal() as session:
        res = await session.execute(
            select(User).where(func.lower(User.email) == normalized_email)
        )
        user = res.scalar_one_or_none()

        if user is None:
            user = User(
                full_name=full_name.strip(),
                email=normalized_email,
                is_active=True,
                is_verified=True,
                role=Role.SUPERADMIN,
            )
            session.add(user)
            await session.flush()
            session.add(
                AuditLog(
                    actor_id=user.id,
                    action=AuditAction.USER_CREATED,
                    entity_type="user",
                    entity_id=str(user.id),
                    after_state={"email": user.email, "role": Role.SUPERADMIN.value, "source": "cli_bootstrap"},
                )
            )
            action_taken = "created"
        else:
            prev_role = user.role.value
            user.role = Role.SUPERADMIN
            user.is_active = True
            user.is_verified = True
            session.add(
                AuditLog(
                    actor_id=user.id,
                    action=AuditAction.USER_ROLE_CHANGED,
                    entity_type="user",
                    entity_id=str(user.id),
                    before_state={"role": prev_role},
                    after_state={"role": Role.SUPERADMIN.value, "source": "cli_bootstrap"},
                )
            )
            action_taken = f"promoted from {prev_role}"

        await session.commit()
        print(f"SUPERADMIN {action_taken}: {user.email} (id={user.id})")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Explicitly bootstrap an initial IdeaLoop AI SUPERADMIN account."
    )
    parser.add_argument(
        "--email",
        default=settings.BOOTSTRAP_SUPERADMIN_EMAIL,
        help="Email address of the SUPERADMIN (must match their Google/Microsoft OAuth email).",
    )
    parser.add_argument(
        "--name",
        default=settings.BOOTSTRAP_SUPERADMIN_NAME or "IdeaLoop SuperAdmin",
        help="Display name for the SUPERADMIN user.",
    )
    args = parser.parse_args()

    if not args.email:
        parser.error("Provide --email or set BOOTSTRAP_SUPERADMIN_EMAIL in environment.")

    asyncio.run(create_or_promote_superadmin(email=args.email, full_name=args.name))


if __name__ == "__main__":
    main()
