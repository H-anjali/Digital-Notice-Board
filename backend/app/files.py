"""Attachment rules (TRD 4.4): allowed types, 10 MB limit, magic-byte check."""
from __future__ import annotations

from .config import get_settings

settings = get_settings()

# extension -> (content type, magic-byte check)
SIGNATURES = {
    ".pdf": ("application/pdf", lambda head: head.startswith(b"%PDF")),
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        lambda head: head.startswith(b"PK\x03\x04"),
    ),
    ".jpg": ("image/jpeg", lambda head: head.startswith(b"\xff\xd8\xff")),
    ".jpeg": ("image/jpeg", lambda head: head.startswith(b"\xff\xd8\xff")),
    ".png": ("image/png", lambda head: head.startswith(b"\x89PNG\r\n\x1a\n")),
}

ALLOWED_HINT = "PDF, DOCX, JPG, or PNG"


class FileRejected(Exception):
    pass


def validate_attachment(file_name: str, data: bytes) -> tuple[str, str]:
    """Return (content type, suffix) or raise FileRejected with a clear reason."""
    if not file_name or "." not in file_name:
        raise FileRejected(f"Only {ALLOWED_HINT} files are allowed.")
    suffix = "." + file_name.rsplit(".", 1)[1].lower()

    entry = SIGNATURES.get(suffix)
    if entry is None:
        raise FileRejected(f"Only {ALLOWED_HINT} files are allowed.")
    content_type, check = entry

    if len(data) == 0:
        raise FileRejected("The file is empty.")
    if len(data) > settings.max_attachment_bytes:
        limit_mb = settings.max_attachment_bytes // (1024 * 1024)
        raise FileRejected(f"The file is larger than {limit_mb} MB.")
    if not check(data[:16]):
        raise FileRejected("The file contents do not match the file type.")

    return content_type, suffix
