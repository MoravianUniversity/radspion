"""Tests for the pngdata CLI."""

from pathlib import Path

import pytest
from PIL import Image

from radspion.tools.pngdata import add_png_text, main


def _write_png(path: Path) -> None:
    image = Image.new("RGB", (2, 2), (1, 2, 3))
    image.putpixel((1, 1), (9, 8, 7))
    image.save(path, format="PNG")


def _pixels(path: Path) -> list[tuple[int, int, int]]:
    with Image.open(path) as image:
        return [image.getpixel((x, y)) for y in range(2) for x in range(2)]


def _text(path: Path) -> dict[str, str]:
    with Image.open(path) as image:
        return dict(image.text)


def test_add_png_text_keeps_pixels_and_stores_text(tmp_path: Path):
    path = tmp_path / "field.png"
    _write_png(path)
    before = _pixels(path)

    add_png_text(path, "Comment", "two words")

    assert _pixels(path) == before
    assert _text(path) == {"Comment": "two words"}
    assert b"tEXt" in path.read_bytes()
    assert not list(tmp_path.glob(".pngdata-*"))


def test_add_png_text_keeps_existing_keys(tmp_path: Path):
    path = tmp_path / "field.png"
    _write_png(path)
    add_png_text(path, "Author", "Ward")
    add_png_text(path, "Comment", "café")

    assert _text(path) == {"Author": "Ward", "Comment": "café"}


def test_add_png_text_rejects_duplicate_without_changing_file(tmp_path: Path):
    path = tmp_path / "field.png"
    _write_png(path)
    add_png_text(path, "Author", "Ward")
    original = path.read_bytes()

    with pytest.raises(ValueError, match="key already exists: Author"):
        add_png_text(path, "Author", "someone else")

    assert path.read_bytes() == original


@pytest.mark.parametrize(
    ("key", "value", "match"),
    [
        ("", "value", "1 to 79 characters"),
        ("a" * 80, "value", "1 to 79 characters"),
        ("bad key", "value", "must not contain spaces"),
        ("bad\nkey", "value", "single line"),
        ("bad\x00key", "value", "null character"),
        ("bad\x01key", "value", "printable Latin-1"),
        ("euro€", "value", "Latin-1"),
        ("Comment", "line\nbreak", "single line"),
        ("Comment", "null\x00byte", "null character"),
        ("Comment", "euro€", "Latin-1"),
    ],
)
def test_add_png_text_rejects_bad_pairs(tmp_path: Path, key: str, value: str, match: str):
    path = tmp_path / "field.png"
    _write_png(path)
    original = path.read_bytes()

    with pytest.raises(ValueError, match=match):
        add_png_text(path, key, value)

    assert path.read_bytes() == original


def test_add_png_text_accepts_79_character_key(tmp_path: Path):
    path = tmp_path / "field.png"
    _write_png(path)
    key = "k" * 79

    add_png_text(path, key, "")

    assert _text(path) == {key: ""}


def test_add_png_text_rejects_missing_and_non_png(tmp_path: Path):
    missing = tmp_path / "missing.png"
    with pytest.raises(ValueError, match="file not found"):
        add_png_text(missing, "Comment", "value")

    gif = tmp_path / "picture.gif"
    Image.new("RGB", (1, 1)).save(gif, format="GIF")
    with pytest.raises(ValueError, match="not a PNG file"):
        add_png_text(gif, "Comment", "value")

    junk = tmp_path / "notes.txt"
    junk.write_bytes(b"not an image")
    with pytest.raises(ValueError, match="not a PNG file"):
        add_png_text(junk, "Comment", "value")


def test_main_writes_and_rejects(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    path = tmp_path / "field.png"
    _write_png(path)

    with pytest.raises(SystemExit) as exc:
        main([str(path), "Title", "two words"])
    assert exc.value.code == 0
    assert str(path.resolve()) in capsys.readouterr().out
    assert _text(path)["Title"] == "two words"

    with pytest.raises(SystemExit) as exc:
        main([str(path), "Title", "again"])
    assert exc.value.code == 1
    assert "key already exists" in capsys.readouterr().err
