"""File storage behind one interface.

The provider is an open decision (TRD section 9). Only this module changes when
College IT picks a provider, so the rest of the backend stays the same.
"""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from .config import get_settings

settings = get_settings()


class Storage:
    def save(self, data: bytes, suffix: str) -> str:
        raise NotImplementedError

    def read(self, key: str) -> bytes:
        raise NotImplementedError

    def delete(self, key: str) -> None:
        raise NotImplementedError


class LocalStorage(Storage):
    """Private folder on disk. Files are never served directly; the API streams them."""

    def __init__(self, root: str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root.resolve() not in path.parents:
            raise ValueError("Invalid storage key")
        return path

    def save(self, data: bytes, suffix: str) -> str:
        key = f"{uuid.uuid4().hex}{suffix}"
        self._path(key).write_bytes(data)
        return key

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        path = self._path(key)
        if path.exists():
            path.unlink()

    def clear(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir(parents=True, exist_ok=True)


def get_storage() -> Storage:
    if settings.storage_backend == "local":
        return LocalStorage(settings.storage_dir)
    raise ValueError(f"Unknown storage backend: {settings.storage_backend}")


storage = get_storage()
