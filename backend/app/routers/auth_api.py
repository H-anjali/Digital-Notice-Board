"""Sign-in endpoints (TRD 4.1)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import current_user, make_dev_token, provision_user
from ..config import get_settings
from ..database import get_db
from ..models import User
from ..schemas import DevLoginIn, TokenOut, UserOut

settings = get_settings()
router = APIRouter(prefix="/api/auth", tags=["auth"])


def to_user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        status=user.status.value,
        can_post=user.can_post,
        approved_at=user.approved_at,
    )


@router.get("/config")
def auth_config():
    """The website uses this to pick the sign-in flow."""
    return {
        "dev_auth": settings.dev_auth,
        "college_domain": settings.college_domain,
        "hod_email": settings.hod_email,
    }


@router.post("/dev-login", response_model=TokenOut)
def dev_login(payload: DevLoginIn, db: Session = Depends(get_db)):
    """Local development only. Turn DEV_AUTH off in production."""
    if not settings.dev_auth:
        raise HTTPException(status_code=404, detail="Not found.")
    user = provision_user(db, payload.email, payload.email, payload.display_name)
    return TokenOut(access_token=make_dev_token(user.email), user=to_user_out(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return to_user_out(user)


@router.post("/session", response_model=UserOut)
def create_session(user: User = Depends(current_user)):
    """Called after Firebase sign-in. Verifies the token and returns the assigned role."""
    return to_user_out(user)
