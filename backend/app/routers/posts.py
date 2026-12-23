"""Posts and attachments (TRD 4.3, 4.4, 5)."""
from __future__ import annotations

from datetime import datetime, timezone

from dateutil.relativedelta import relativedelta
from fastapi import APIRouter, Depends, File, Header, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import current_user, require_poster
from ..config import get_settings
from ..database import get_db
from ..files import FileRejected, validate_attachment
from ..models import (
    Attachment,
    Area,
    Notification,
    Post,
    PostStatus,
    Role,
    User,
    utcnow,
)
from ..schemas import (
    AttachmentOut,
    MessageOut,
    PinIn,
    PostCreate,
    PostOut,
    PostUpdate,
)
from ..storage import storage

settings = get_settings()
router = APIRouter(prefix="/api", tags=["posts"])


def _expiry(created: datetime) -> datetime:
    return created + relativedelta(months=settings.attachment_lifetime_months)


def to_post_out(post: Post) -> PostOut:
    return PostOut(
        id=post.id,
        area=post.area,
        title=post.title,
        body=post.body,
        link_url=post.link_url,
        status=post.status,
        pinned=post.pinned,
        pinned_at=post.pinned_at,
        created_at=post.created_at,
        updated_at=post.updated_at,
        expires_at=post.expires_at,
        author_id=post.author_id,
        author_name=post.author.display_name or post.author.email,
        author_role=post.author.role,
        attachments=[
            AttachmentOut(
                id=att.id,
                file_name=att.file_name,
                content_type=att.content_type,
                size_bytes=att.size_bytes,
                expires_at=att.expires_at,
                available=att.is_available,
                download_url=f"/api/attachments/{att.id}" if att.is_available else None,
            )
            for att in post.attachments
        ],
    )


def _load_post(db: Session, post_id: int) -> Post:
    post = db.scalar(
        select(Post)
        .options(selectinload(Post.attachments), selectinload(Post.author))
        .where(Post.id == post_id)
    )
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found.")
    return post


def _can_change(post: Post, user: User) -> bool:
    """Owners change their own posts; the HOD changes any post (TRD 4.2)."""
    if user.role == Role.hod:
        return True
    return post.author_id == user.id and user.can_post


# ------------------------------------------------------------------- list


@router.get("/posts", response_model=list[PostOut])
def list_posts(
    area: Area | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Posts newest first. Deleted and expired posts never appear in the feed."""
    stmt = (
        select(Post)
        .options(selectinload(Post.attachments), selectinload(Post.author))
        .where(Post.status == PostStatus.published)
        .order_by(Post.created_at.desc(), Post.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if area is not None:
        stmt = stmt.where(Post.area == area)
    posts = db.scalars(stmt).all()
    return [to_post_out(post) for post in posts]


@router.get("/posts/{post_id}", response_model=PostOut)
def get_post(
    post_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    post = _load_post(db, post_id)
    if post.status != PostStatus.published and not _can_change(post, user):
        raise HTTPException(status_code=404, detail="Post not found.")
    return to_post_out(post)


# ----------------------------------------------------------------- create


@router.post("/posts", response_model=PostOut, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user: User = Depends(require_poster),
    db: Session = Depends(get_db),
):
    if not payload.body.strip() and not payload.link_url and not payload.title:
        raise HTTPException(status_code=422, detail="Add some text, a title, or a link.")

    if idempotency_key:
        existing = db.scalar(select(Post).where(Post.idempotency_key == idempotency_key))
        if existing is not None:
            # A retry after a lost response must not create a duplicate post.
            return to_post_out(_load_post(db, existing.id))

    now = utcnow()
    post = Post(
        area=payload.area,
        title=payload.title,
        body=payload.body,
        link_url=payload.link_url,
        author_id=user.id,
        status=PostStatus.published,
        created_at=now,
        updated_at=now,
        expires_at=_expiry(now),
        idempotency_key=idempotency_key,
    )
    db.add(post)
    db.flush()
    _notify_students(db, post)
    db.commit()
    return to_post_out(_load_post(db, post.id))


def _notify_students(db: Session, post: Post) -> None:
    """One in-website notification per student. Edits and deletes do not notify."""
    students = db.scalars(select(User).where(User.role == Role.student)).all()
    label = post.area.value.replace("_", " ").title()
    message = f"New {label} post from {post.author.display_name or post.author.email}"
    for student in students:
        db.add(
            Notification(
                user_id=student.id,
                post_id=post.id,
                area=post.area,
                message=message,
            )
        )


# ------------------------------------------------------------------- pin


@router.post("/posts/{post_id}/pin", response_model=PostOut)
def pin_post(
    post_id: int,
    payload: PinIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Pin a post to the home noticeboard. HOD pins any post; faculty pins own posts."""
    post = _load_post(db, post_id)
    if post.status != PostStatus.published:
        raise HTTPException(status_code=409, detail="This post is closed and cannot be pinned.")
    if not _can_change(post, user):
        raise HTTPException(status_code=403, detail="Only the HOD or the post author can pin this post.")

    post.pinned = payload.pinned
    post.pinned_at = utcnow() if payload.pinned else None
    db.commit()
    return to_post_out(_load_post(db, post.id))


# ------------------------------------------------------------------ edit


@router.patch("/posts/{post_id}", response_model=PostOut)
def update_post(
    post_id: int,
    payload: PostUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    post = _load_post(db, post_id)
    if post.status != PostStatus.published:
        raise HTTPException(status_code=409, detail="This post is closed and cannot be edited.")
    if not _can_change(post, user):
        raise HTTPException(status_code=403, detail="You can change only your own posts.")

    data = payload.model_dump(exclude_unset=True)
    for field in ("title", "body", "link_url"):
        if field in data:
            setattr(post, field, data[field])
    post.updated_at = utcnow()
    db.commit()
    return to_post_out(_load_post(db, post.id))


# ---------------------------------------------------------------- delete


@router.delete("/posts/{post_id}", response_model=MessageOut)
def delete_post(
    post_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Soft delete: the row stays for audit and leaves the student feed."""
    post = _load_post(db, post_id)
    if not _can_change(post, user):
        raise HTTPException(status_code=403, detail="You can delete only your own posts.")
    if post.status == PostStatus.deleted:
        return MessageOut(message="Post is already deleted.")

    post.status = PostStatus.deleted
    post.deleted_by_id = user.id
    post.deleted_at = utcnow()
    db.commit()
    return MessageOut(message="Post deleted.")


# ----------------------------------------------------------- attachments


@router.post(
    "/posts/{post_id}/attachments",
    response_model=PostOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    post_id: int,
    files: list[UploadFile] = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    db.expire_all()
    post = _load_post(db, post_id)
    if post.status != PostStatus.published:
        raise HTTPException(status_code=409, detail="This post is closed.")
    if not _can_change(post, user):
        raise HTTPException(status_code=403, detail="You can change only your own posts.")

    # Check all files before saving any of them.
    checked: list[tuple[str, bytes, str, str]] = []
    for upload in files:
        data = await upload.read()
        try:
            content_type, suffix = validate_attachment(upload.filename or "", data)
        except FileRejected as exc:
            raise HTTPException(status_code=413 if "larger" in str(exc) else 422, detail=str(exc))
        checked.append((upload.filename or "file", data, content_type, suffix))

    now = utcnow()
    for name, data, content_type, suffix in checked:
        key = storage.save(data, suffix)
        db.add(
            Attachment(
                post_id=post.id,
                storage_key=key,
                file_name=name,
                content_type=content_type,
                size_bytes=len(data),
                uploaded_at=now,
                expires_at=_expiry(now),
            )
        )
    db.commit()
    db.expire_all()  # reload so the response shows the new attachments
    return to_post_out(_load_post(db, post.id))


@router.get("/attachments/{attachment_id}")
def download_attachment(
    attachment_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Files are private: only signed-in users get them, and only while available."""
    att = db.get(Attachment, attachment_id)
    if att is None or att.removed_at is not None:
        raise HTTPException(status_code=404, detail="This file is no longer available.")

    try:
        data = storage.read(att.storage_key)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="This file is no longer available.")

    return Response(
        content=data,
        media_type=att.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{att.file_name}"',
            "Cache-Control": "private, no-store",
        },
    )
