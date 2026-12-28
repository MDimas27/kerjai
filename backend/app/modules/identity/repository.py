"""Identity repositories (FR-002, FR-003)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity.models import (
    MEMBERSHIP_ACTIVE,
    InviteToken,
    Membership,
    User,
    UserSession,
)


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def any_exists(self) -> bool:
        return self.db.execute(select(User.id).limit(1)).first() is not None


class MembershipRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, membership: Membership) -> Membership:
        self.db.add(membership)
        self.db.flush()
        return membership

    def list_active_for_user(self, user_id: UUID) -> list[Membership]:
        stmt = (
            select(Membership)
            .where(Membership.user_id == user_id, Membership.status == MEMBERSHIP_ACTIVE)
            .order_by(Membership.created_at.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def find_active(
        self, user_id: UUID, workspace_id: UUID, company_id: UUID | None = None
    ) -> Membership | None:
        stmt = select(Membership).where(
            Membership.user_id == user_id,
            Membership.workspace_id == workspace_id,
            Membership.status == MEMBERSHIP_ACTIVE,
        )
        if company_id is not None:
            stmt = stmt.where(Membership.company_id == company_id)
        return self.db.execute(stmt).scalars().first()


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, session: UserSession) -> UserSession:
        self.db.add(session)
        self.db.flush()
        return session

    def get_by_token_hash(self, token_hash: str) -> UserSession | None:
        stmt = select(UserSession).where(UserSession.token_hash == token_hash)
        return self.db.execute(stmt).scalar_one_or_none()


class InviteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, invite: InviteToken) -> InviteToken:
        self.db.add(invite)
        self.db.flush()
        return invite

    def get_by_token_hash(self, token_hash: str) -> InviteToken | None:
        stmt = select(InviteToken).where(InviteToken.token_hash == token_hash)
        return self.db.execute(stmt).scalar_one_or_none()
