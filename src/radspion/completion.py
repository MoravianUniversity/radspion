"""Mission completion kinds, file limits, and digest helpers."""

from __future__ import annotations

import hashlib
from pathlib import Path

COMPLETION_KIND_TEXT = "text"
COMPLETION_KIND_FILE = "file"
UPLOAD_MAX_BYTES = 3 * 1024 * 1024
# Flask/nginx allow a little more than the file cap so multipart overhead fits.
REQUEST_MAX_BYTES = 4 * 1024 * 1024


class CompletionFileError(Exception):
    """Raised when a pack completion file is missing or invalid."""


def sha256_hex(data: bytes) -> str:
    """Return the SHA-256 hex digest of ``data``."""
    return hashlib.sha256(data).hexdigest()


def validate_completion_filename(filename: object, slug: str) -> str:
    """Return a pack-relative completion filename, or raise CompletionFileError."""
    if not isinstance(filename, str) or not filename.strip():
        raise CompletionFileError(
            f"Mission {slug!r}: completion_file must be a non-empty filename",
        )
    name = filename.strip()
    if name in {".", ".."} or "/" in name or "\\" in name or Path(name).name != name:
        raise CompletionFileError(
            f"Mission {slug!r}: completion_file must be a filename in the mission folder",
        )
    return name


def load_completion_file(mission_dir: Path, filename: str, slug: str) -> bytes:
    """Read and validate the expected answer file for a file-completion mission."""
    path = mission_dir / filename
    if not path.is_file():
        raise CompletionFileError(f"Mission {slug!r}: missing completion file {path}")
    data = path.read_bytes()
    if not data:
        raise CompletionFileError(f"Mission {slug!r}: completion file {filename!r} is empty")
    if len(data) > UPLOAD_MAX_BYTES:
        raise CompletionFileError(
            f"Mission {slug!r}: completion file {filename!r} exceeds {UPLOAD_MAX_BYTES} bytes",
        )
    return data
