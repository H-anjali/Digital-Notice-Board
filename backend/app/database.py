"""Database session and base class."""
from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings

settings = get_settings()

connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables. Replace with Alembic migrations before production."""
    from . import models  # noqa: F401  (register models)

    Base.metadata.create_all(bind=engine)
    _add_missing_columns()


def _add_missing_columns() -> None:
    """Small in-place update for an existing database (no migrations yet)."""
    columns = {col["name"] for col in inspect(engine).get_columns("posts")}
    with engine.begin() as conn:
        if "pinned" not in columns:
            conn.execute(text("ALTER TABLE posts ADD COLUMN pinned BOOLEAN NOT NULL DEFAULT FALSE"))
        if "pinned_at" not in columns:
            conn.execute(text("ALTER TABLE posts ADD COLUMN pinned_at TIMESTAMP NULL"))
