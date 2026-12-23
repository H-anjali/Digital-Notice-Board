"""HOD admin screen: faculty approvals and account review (PRD section 2)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_hod
from ..database import get_db
from ..models import AccountStatus, Role, User, utcnow
from ..schemas import MessageOut, PendingFacultyOut

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/faculty", response_model=list[PendingFacultyOut])
def list_faculty(
    _: User = Depends(require_hod), db: Session = Depends(get_db)
):
    rows = db.scalars(
        select(User).where(User.role == Role.faculty).order_by(User.created_at.desc())
    ).all()
    return [
        PendingFacultyOut(
            id=row.id,
            email=row.email,
            display_name=row.display_name,
            status=row.status.value,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.post("/faculty/{user_id}/approve", response_model=MessageOut)
def approve_faculty(
    user_id: int,
    hod: User = Depends(require_hod),
    db: Session = Depends(get_db),
):
    """Approve once. The approver and the time are recorded."""
    target = db.get(User, user_id)
    if target is None or target.role != Role.faculty:
        raise HTTPException(status_code=404, detail="Faculty account not found.")
    if target.status == AccountStatus.active:
        return MessageOut(message="This account is already approved.")

    target.status = AccountStatus.active
    target.approved_by_id = hod.id
    target.approved_at = utcnow()
    db.commit()
    return MessageOut(message=f"{target.email} can now post.")


@router.post("/faculty/{user_id}/block", response_model=MessageOut)
def block_faculty(
    user_id: int,
    hod: User = Depends(require_hod),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if target is None or target.role != Role.faculty:
        raise HTTPException(status_code=404, detail="Faculty account not found.")
    target.status = AccountStatus.blocked
    db.commit()
    return MessageOut(message=f"{target.email} can no longer post.")
