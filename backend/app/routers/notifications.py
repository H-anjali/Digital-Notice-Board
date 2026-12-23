"""Notification history for students (TRD 4.5)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import current_user
from ..database import get_db
from ..models import Area, Notification, Post, PostStatus, User
from ..schemas import MessageOut, NotificationOut

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Past notifications stay available. Deleted posts keep their notification."""
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [
        NotificationOut(
            id=row.id,
            post_id=row.post_id,
            area=row.area,
            message=row.message,
            read=row.read,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.get("/unread-count")
def unread_count(user: User = Depends(current_user), db: Session = Depends(get_db)):
    count = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id, Notification.read.is_(False)
        )
    )
    return {"count": int(count or 0)}


@router.post("/{notification_id}/read", response_model=MessageOut)
def mark_read(
    notification_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Notification not found.")
    row.read = True
    db.commit()
    return MessageOut(message="Marked as read.")


@router.post("/read-all", response_model=MessageOut)
def mark_all_read(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Notification).where(Notification.user_id == user.id, Notification.read.is_(False))
    ).all()
    for row in rows:
        row.read = True
    db.commit()
    return MessageOut(message=f"{len(rows)} notifications marked as read.")


@router.delete("/{notification_id}", response_model=MessageOut)
def dismiss(
    notification_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Remove one entry from this student's history. The post is not changed."""
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Notification not found.")
    db.delete(row)
    db.commit()
    return MessageOut(message="Notification removed.")
