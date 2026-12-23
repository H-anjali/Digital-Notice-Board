"""Request and response models."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import Area, PostStatus, Role


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str | None
    role: Role
    status: str
    can_post: bool
    approved_at: datetime | None


class DevLoginIn(BaseModel):
    email: str
    display_name: str | None = None

    @field_validator("email")
    @classmethod
    def lower(cls, value: str) -> str:
        return value.strip().lower()


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AttachmentOut(BaseModel):
    id: int
    file_name: str
    content_type: str
    size_bytes: int
    expires_at: datetime
    available: bool
    download_url: str | None


class PostOut(BaseModel):
    id: int
    area: Area
    title: str | None
    body: str
    link_url: str | None
    status: PostStatus
    pinned: bool = False
    pinned_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    author_id: int
    author_name: str | None
    author_role: Role
    attachments: list[AttachmentOut] = Field(default_factory=list)


class PostCreate(BaseModel):
    area: Area
    title: str | None = Field(default=None, max_length=200)
    body: str = Field(default="", max_length=20000)
    link_url: str | None = Field(default=None, max_length=1000)


class PinIn(BaseModel):
    pinned: bool


class PostUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    body: str | None = Field(default=None, max_length=20000)
    link_url: str | None = Field(default=None, max_length=1000)


class NotificationOut(BaseModel):
    id: int
    post_id: int
    area: Area
    message: str
    read: bool
    created_at: datetime


class PendingFacultyOut(BaseModel):
    id: int
    email: str
    display_name: str | None
    status: str
    created_at: datetime


class MessageOut(BaseModel):
    message: str
