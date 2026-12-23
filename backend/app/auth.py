"""Sign-in and authorization (TRD 4.1, 4.2).

The backend is the authority for roles. Two token sources are supported:

* Firebase ID tokens, when FIREBASE_PROJECT_ID is set and credentials exist.
* Dev tokens signed with DEV_AUTH_SECRET, only when DEV_AUTH is true.

Every protected request resolves the token to a User row and checks the role,
the faculty status, and (for post changes) the post owner.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db
from .models import AccountStatus, Role, User

settings = get_settings()

DEV_TOKEN_TTL = timedelta(hours=12)
DEV_ISSUER = "department-website-dev"

# Local part of a student address starts with the numeric roll number.
_STUDENT_LOCAL = re.compile(r"^\d")
_NAME_LOCAL = re.compile(r"^[a-z][a-z0-9._-]*$")


class RoleDenied(Exception):
    """The address does not match an approved college pattern."""


def assign_role(email: str) -> Role:
    """Apply the role rules from TRD 4.1, in order."""
    email = email.strip().lower()
    if email == settings.hod_email:
        return Role.hod
    local, _, domain = email.partition("@")
    if domain != settings.college_domain:
        raise RoleDenied(email)
    if _STUDENT_LOCAL.match(local):
        return Role.student
    if _NAME_LOCAL.match(local):
        return Role.faculty
    raise RoleDenied(email)


def initial_status(role: Role) -> AccountStatus:
    """Faculty needs HOD approval before it can post."""
    return AccountStatus.pending if role == Role.faculty else AccountStatus.active


def provision_user(db: Session, external_id: str, email: str, display_name: str | None) -> User:
    """Find the user, or create it from the verified college email.

    The HOD account needs no setup step: role rule 1 creates it on first sign-in.
    """
    user = db.scalar(select(User).where(User.external_id == external_id))
    if user is not None:
        return user

    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is not None:
        user.external_id = external_id
        return user

    try:
        role = assign_role(email)
    except RoleDenied:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This address is not a department college account. "
            "Contact the HOD or College IT for access.",
        )

    user = User(
        external_id=external_id,
        email=email.lower(),
        display_name=display_name,
        role=role,
        status=initial_status(role),
        email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ---------------------------------------------------------------- dev tokens


def make_dev_token(email: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": email.lower(),
        "email": email.lower(),
        "iss": DEV_ISSUER,
        "iat": int(now.timestamp()),
        "exp": int((now + DEV_TOKEN_TTL).timestamp()),
    }
    return jwt.encode(payload, settings.dev_auth_secret, algorithm="HS256")


def _decode_dev_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.dev_auth_secret,
        algorithms=["HS256"],
        issuer=DEV_ISSUER,
    )


# ---------------------------------------------------------- firebase tokens


def _verify_firebase_token(token: str) -> dict:
    """Verify a Firebase ID token. Needs the Firebase Admin SDK and credentials."""
    try:
        import firebase_admin  # type: ignore
        from firebase_admin import auth as fb_auth  # type: ignore
        from firebase_admin import credentials  # type: ignore
    except ImportError:  # pragma: no cover - optional dependency
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Firebase sign-in is not configured on the server.",
        )

    if not firebase_admin._apps:
        cred = credentials.Certificate(settings.firebase_credentials_file)
        firebase_admin.initialize_app(cred, {"projectId": settings.firebase_project_id})

    try:
        return fb_auth.verify_id_token(token)
    except Exception:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session token.")


# ------------------------------------------------------------------ guards


def current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in required.")
    token = authorization.split(" ", 1)[1].strip()

    payload: dict
    if settings.dev_auth:
        try:
            payload = _decode_dev_token(token)
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session."
            )
        external_id = payload["sub"]
        email = payload.get("email", external_id)
        name = None
    else:
        payload = _verify_firebase_token(token)
        external_id = payload.get("uid", "")
        email = payload.get("email", "")
        name = payload.get("name")
        if not payload.get("email_verified"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Verify your email address first."
            )

    user = provision_user(db, external_id, email, name)
    if user.status == AccountStatus.blocked:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is blocked.")
    return user


def require_poster(user: User = Depends(current_user)) -> User:
    if not user.can_post:
        if user.role == Role.faculty and user.status == AccountStatus.pending:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your faculty account waits for HOD approval.",
            )
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Posting is not allowed.")
    return user


def require_hod(user: User = Depends(current_user)) -> User:
    if user.role != Role.hod:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only the HOD can do this."
        )
    return user
