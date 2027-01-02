"""Tests for completion-file helpers."""

from pathlib import Path

import pytest

from radspion.completion import (
    UPLOAD_MAX_BYTES,
    CompletionFileError,
    load_completion_file,
    sha256_hex,
    validate_completion_filename,
)
from tests.helpers import BETA_FILE_DIGEST, BETA_FILE_PAYLOAD


def test_sha256_hex_matches_known_payload():
    assert sha256_hex(BETA_FILE_PAYLOAD) == BETA_FILE_DIGEST


def test_validate_completion_filename_accepts_plain_name():
    assert validate_completion_filename(" memo.docx ", "recover-memo") == "memo.docx"


@pytest.mark.parametrize("filename", ["", "  ", "../secret.bin", "dir/file.bin", "a\\b.bin"])
def test_validate_completion_filename_rejects_paths(filename: str):
    with pytest.raises(CompletionFileError, match="completion_file"):
        validate_completion_filename(filename, "alpha")


def test_load_completion_file_reads_bytes(tmp_path: Path):
    mission_dir = tmp_path / "alpha"
    mission_dir.mkdir()
    (mission_dir / "answer.bin").write_bytes(BETA_FILE_PAYLOAD)

    assert load_completion_file(mission_dir, "answer.bin", "alpha") == BETA_FILE_PAYLOAD


def test_load_completion_file_rejects_missing_empty_and_oversize(tmp_path: Path):
    mission_dir = tmp_path / "alpha"
    mission_dir.mkdir()

    with pytest.raises(CompletionFileError, match="missing"):
        load_completion_file(mission_dir, "missing.bin", "alpha")

    (mission_dir / "empty.bin").write_bytes(b"")
    with pytest.raises(CompletionFileError, match="empty"):
        load_completion_file(mission_dir, "empty.bin", "alpha")

    (mission_dir / "huge.bin").write_bytes(b"x" * (UPLOAD_MAX_BYTES + 1))
    with pytest.raises(CompletionFileError, match="exceeds"):
        load_completion_file(mission_dir, "huge.bin", "alpha")
