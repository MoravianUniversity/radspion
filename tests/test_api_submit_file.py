"""Tests for file-mission submit and recovered-file download."""

from io import BytesIO

from radspion.web.api import INVALID_SUBMIT_MESSAGE
from radspion.web.session_keys import SESSION_USER_ID
from tests.helpers import (
    BETA_FILE_FILENAME,
    BETA_FILE_PAYLOAD,
    GAMMA_FILE_FILENAME,
    GAMMA_FILE_PAYLOAD,
    SAMPLE_AGENTS,
)


def _sign_in(client, agent: str) -> None:
    with client.session_transaction() as sess:
        sess[SESSION_USER_ID] = SAMPLE_AGENTS[agent]["id"]


def test_file_submit_success(testing_storyline_client):
    _sign_in(testing_storyline_client, "alice")

    response = testing_storyline_client.post(
        "/api/missions/es-beta/submit",
        data={"file": (BytesIO(BETA_FILE_PAYLOAD), "renamed.bin")},
    )
    assert response.status_code == 200
    assert response.get_json()["outcome"] == "success"


def test_text_file_submit_success(testing_storyline_client):
    _sign_in(testing_storyline_client, "alice")

    response = testing_storyline_client.post(
        "/api/missions/es-gamma/submit",
        data={"file": (BytesIO(GAMMA_FILE_PAYLOAD), "notes.txt")},
    )
    assert response.status_code == 200
    assert response.get_json()["outcome"] == "success"


def test_file_submit_wrong_bytes_are_invalid(testing_storyline_client):
    _sign_in(testing_storyline_client, "alice")

    response = testing_storyline_client.post(
        "/api/missions/es-beta/submit",
        data={"file": (BytesIO(b"WRONG"), "es-beta.bin")},
    )
    assert response.status_code == 200
    assert response.get_json() == {"outcome": "invalid", "message": INVALID_SUBMIT_MESSAGE}


def test_file_submit_rejects_json_and_missing_file(testing_storyline_client):
    _sign_in(testing_storyline_client, "alice")

    json_response = testing_storyline_client.post(
        "/api/missions/es-beta/submit",
        json={"completion_data": "nope"},
    )
    assert json_response.status_code == 400
    assert json_response.get_json() == {"error": "missing file"}

    missing = testing_storyline_client.post("/api/missions/es-beta/submit", data={})
    assert missing.status_code == 400
    assert missing.get_json() == {"error": "missing file"}


def test_file_submit_rejects_empty_file(testing_storyline_client):
    _sign_in(testing_storyline_client, "alice")

    response = testing_storyline_client.post(
        "/api/missions/es-beta/submit",
        data={"file": (BytesIO(b""), "empty.bin")},
    )
    assert response.status_code == 400
    assert response.get_json() == {"error": "missing file"}


def test_text_submit_rejects_multipart(testing_storyline_client):
    _sign_in(testing_storyline_client, "charlie")

    response = testing_storyline_client.post(
        "/api/missions/es-alpha/submit",
        data={"file": (BytesIO(b"COMPLETE es-alpha"), "answer.txt")},
    )
    assert response.status_code == 400
    assert response.get_json() == {"error": "missing completion_data"}


def test_file_submit_rejects_oversize(testing_storyline_client):
    _sign_in(testing_storyline_client, "alice")

    response = testing_storyline_client.post(
        "/api/missions/es-beta/submit",
        data={"file": (BytesIO(b"x" * (3 * 1024 * 1024 + 1)), "huge.bin")},
    )
    assert response.status_code == 413
    assert response.get_json() == {"error": "file too large"}


def test_file_submit_already_done(testing_storyline_client):
    _sign_in(testing_storyline_client, "bob")

    response = testing_storyline_client.post(
        "/api/missions/es-beta/submit",
        data={"file": (BytesIO(BETA_FILE_PAYLOAD), "es-beta.bin")},
    )
    assert response.status_code == 200
    assert response.get_json()["outcome"] == "already_done"


def test_completed_file_mission_download(testing_storyline_client):
    _sign_in(testing_storyline_client, "bob")

    page = testing_storyline_client.get("/agent/missions/es-beta")
    body = page.data.decode()
    assert page.status_code == 200
    assert BETA_FILE_FILENAME in body
    assert "Download file" in body
    assert "recovered-data__value" not in body

    download = testing_storyline_client.get("/agent/missions/es-beta/recovered-file")
    assert download.status_code == 200
    assert download.data == BETA_FILE_PAYLOAD
    assert BETA_FILE_FILENAME in download.headers["Content-Disposition"]

    gamma_download = testing_storyline_client.get("/agent/missions/es-gamma/recovered-file")
    assert gamma_download.status_code == 200
    assert gamma_download.data == GAMMA_FILE_PAYLOAD
    assert GAMMA_FILE_FILENAME in gamma_download.headers["Content-Disposition"]


def test_active_file_mission_hides_answer_and_download(testing_storyline_client):
    _sign_in(testing_storyline_client, "alice")

    page = testing_storyline_client.get("/agent/missions/es-beta")
    body = page.data.decode()
    assert page.status_code == 200
    assert 'data-submission-kind="file"' in body
    assert "Upload the file you recovered" in body
    assert 'name="completion_data"' not in body
    assert BETA_FILE_FILENAME not in body
    assert BETA_FILE_PAYLOAD.decode("latin1") not in body

    download = testing_storyline_client.get("/agent/missions/es-beta/recovered-file")
    assert download.status_code == 404
