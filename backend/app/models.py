"""Database models (TRD section 6)."""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, enum.Enum):
    student = "student"
    faculty = "faculty"
    hod = "hod"


class AccountStatus(str, enum.Enum):
    # Students and the HOD are active immediately. Faculty starts pending.
    pending = "pending"
    active = "active"
    blocked = "blocked"


class Area(str, enum.Enum):
    attendance = "attendance"
    exam = "exam"
    opportunities = "opportunities"
    announcements = "announcements"


# Areas where the post is removed together with its expired file (PRD section 3).
AREAS_REMOVED_WITH_FILE = {Area.attendance, Area.exam}


class PostStatus(str, enum.Enum):
    published = "published"
    deleted = "deleted"
    expired = "expired"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Firebase UID once Firebase sign-in is enabled. Holds the college email in dev mode.
    external_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    role: Mapped[Role] = mapped_column(Enum(Role), nullable=False)
    status: Mapped[AccountStatus] = mapped_column(Enum(AccountStatus), nullable=False)

    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    @property
    def can_post(self) -> bool:
        if self.status != AccountStatus.active:
            return False
        return self.role in (Role.faculty, Role.hod)


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_posts_idempotency_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    area: Mapped[Area] = mapped_column(Enum(Area), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    link_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    author: Mapped[User] = relationship(foreign_keys=[author_id])

    status: Mapped[PostStatus] = mapped_column(Enum(PostStatus), default=PostStatus.published)

    # A pinned post is shown in the "Important" area of the home noticeboard.
    pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pinned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    deleted_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Guards against a duplicate post when the author retries a request whose
    # response was lost (TRD 4.3).
    idempotency_key: Mapped[str | None] = mapped_column(String(100), nullable=True)

    attachments: Mapped[list["Attachment"]] = relationship(
        back_populates="post", cascade="all, delete-orphan"
    )


class Attachment(Base):
    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id"), nullable=False, index=True)
    post: Mapped[Post] = relationship(back_populates="attachments")

    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)

    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    # Set when the file is removed at expiry.
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    @property
    def is_available(self) -> bool:
        return self.removed_at is None


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("user_id", "post_id", name="uq_notification_user_post"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id"), nullable=False, index=True)
    post: Mapped[Post] = relationship()

    area: Mapped[Area] = mapped_column(Enum(Area), nullable=False)
    message: Mapped[str] = mapped_column(String(300), nullable=False)
    read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
