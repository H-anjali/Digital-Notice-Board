"""Six-month attachment expiry (PRD section 3, TRD 4.4).

Run once:
    python -m app.jobs.expiry
Run in a loop (for the pilot):
    python -m app.jobs.expiry --loop --interval 3600
"""
from __future__ import annotations

import argparse
import time
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import SessionLocal, init_db
from ..models import AREAS_REMOVED_WITH_FILE, Attachment, Post, PostStatus, utcnow
from ..storage import storage

settings = get_settings()


def run_expiry(db: Session, now: datetime | None = None) -> dict:
    """Remove expired files and close the posts that must go with them."""
    now = now or utcnow()
    files_removed = 0
    posts_expired = 0

    expired_attachments = db.scalars(
        select(Attachment).where(
            Attachment.expires_at <= now, Attachment.removed_at.is_(None)
        )
    ).all()
    for att in expired_attachments:
        try:
            storage.delete(att.storage_key)
        except Exception:  # noqa: BLE001 - keep going, record the removal
            pass
        att.removed_at = now
        files_removed += 1

    # Attendance and Exam Information posts are removed together with the file.
    closed_posts = db.scalars(
        select(Post).where(
            Post.status == PostStatus.published,
            Post.expires_at <= now,
            Post.area.in_(AREAS_REMOVED_WITH_FILE),
        )
    ).all()
    for post in closed_posts:
        post.status = PostStatus.expired
        posts_expired += 1

    db.commit()
    return {
        "ran_at": now.astimezone(timezone.utc).isoformat(),
        "files_removed": files_removed,
        "posts_expired": posts_expired,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Attachment expiry job")
    parser.add_argument("--loop", action="store_true", help="Run repeatedly")
    parser.add_argument("--interval", type=int, default=3600, help="Seconds between runs")
    args = parser.parse_args()

    init_db()
    while True:
        with SessionLocal() as db:
            print(run_expiry(db), flush=True)
        if not args.loop:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
