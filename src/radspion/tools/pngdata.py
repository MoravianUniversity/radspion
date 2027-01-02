"""Add one Latin-1 tEXt chunk to a PNG file, replacing that file."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from PIL.PngImagePlugin import PngInfo

KEY_MIN_LENGTH = 1
KEY_MAX_LENGTH = 79


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Add one tEXt chunk to a PNG file, replacing the file in place.",
    )
    parser.add_argument("filename", type=Path, help="PNG file to update")
    parser.add_argument("key", help="Keyword (no spaces, 1 to 79 Latin-1 characters)")
    parser.add_argument(
        "value",
        help="Text to store. Quote the value if it contains spaces.",
    )
    return parser.parse_args(argv)


def _latin1_bytes(text: str, label: str) -> bytes:
    try:
        return text.encode("latin-1", "strict")
    except UnicodeEncodeError as exc:
        msg = f"{label} must contain only Latin-1 characters"
        raise ValueError(msg) from exc


def validate_key(key: str) -> None:
    """Reject a keyword Pillow would not store as a single valid tEXt key."""
    raw = _latin1_bytes(key, "key")
    if not KEY_MIN_LENGTH <= len(raw) <= KEY_MAX_LENGTH:
        msg = "key must be 1 to 79 characters"
        raise ValueError(msg)
    if b"\n" in raw or b"\r" in raw:
        msg = "key must be a single line"
        raise ValueError(msg)
    if b"\x00" in raw:
        msg = "key must not contain a null character"
        raise ValueError(msg)
    if any(chr(byte).isspace() for byte in raw):
        msg = "key must not contain spaces"
        raise ValueError(msg)
    if any(not (33 <= byte <= 126 or 161 <= byte <= 255) for byte in raw):
        msg = "key must be printable Latin-1"
        raise ValueError(msg)


def validate_value(value: str) -> None:
    """Reject a value that cannot be stored as one uncompressed tEXt line."""
    raw = _latin1_bytes(value, "value")
    if b"\n" in raw or b"\r" in raw:
        msg = "value must be a single line"
        raise ValueError(msg)
    if b"\x00" in raw:
        msg = "value must not contain a null character"
        raise ValueError(msg)


def add_png_text(path: Path, key: str, value: str) -> None:
    """Copy ``path`` to a new PNG with ``key`` added, then replace ``path``."""
    validate_key(key)
    validate_value(value)
    if not path.is_file():
        msg = f"file not found: {path}"
        raise ValueError(msg)

    try:
        with Image.open(path) as image:
            if image.format != "PNG":
                msg = f"not a PNG file: {path}"
                raise ValueError(msg)
            image.load()
            if key in image.text:
                msg = f"key already exists: {key}"
                raise ValueError(msg)
            info = PngInfo()
            for existing_key, existing_value in image.text.items():
                info.add_text(existing_key, existing_value)
            info.add_text(key, value)
            updated = image.copy()
    except UnidentifiedImageError as exc:
        msg = f"not a PNG file: {path}"
        raise ValueError(msg) from exc

    fd, tmp_name = tempfile.mkstemp(prefix=".pngdata-", suffix=".png", dir=path.parent)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        updated.save(tmp_path, format="PNG", pnginfo=info)
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> None:
    args = parse_args(list(sys.argv[1:] if argv is None else argv))
    path = args.filename.expanduser().resolve()
    try:
        add_png_text(path, args.key, args.value)
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print(path)
    raise SystemExit(0)


if __name__ == "__main__":  # pragma: no cover
    main()
