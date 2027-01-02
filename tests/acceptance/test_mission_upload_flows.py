"""File-mission Recovered Data: attach a file, upload it, and download the archive."""

from playwright.sync_api import Page, expect
from tests.acceptance.conftest import LiveApp
from tests.acceptance.helpers.clearance import (
    dismiss_transmission_modal_ok,
    expect_transmission_outcome_heading,
)
from tests.acceptance.helpers.mission_detail import (
    attach_mission_file,
    dismiss_data_accepted_reload_mission,
    expect_mission_page_status,
    open_mission,
)
from tests.helpers import (
    BETA_FILE_FILENAME,
    BETA_FILE_PAYLOAD,
    GAMMA_FILE_FILENAME,
    GAMMA_FILE_PAYLOAD,
)


def test_file_mission_shows_upload_form_without_text_area(
    page: Page, live_app: LiveApp, login_as
) -> None:
    open_mission(page, live_app.base_url, login_as, "alice", "es-beta")

    expect(page.locator("#recovered-data-input")).to_have_count(0)
    expect(page.locator(".recover__upload-btn")).to_have_text("Upload file")
    expect(page.locator("form.recovered-data-form")).to_have_attribute(
        "data-submission-kind", "file"
    )


def test_upload_attaches_then_submits_through_modal(
    page: Page, live_app: LiveApp, login_as
) -> None:
    """Attaching only names the file; Submit uploads, processes, and completes the mission."""
    open_mission(page, live_app.base_url, login_as, "alice", "es-beta")

    attach_mission_file(page, "renamed.bin", BETA_FILE_PAYLOAD)
    status = page.locator(".recover__upload-status")
    expect(status).to_be_visible()
    expect(status).to_contain_text("renamed.bin")
    expect(page.locator(".recover__upload-btn")).to_have_text("Replace file")
    expect(page.locator("[data-transmission-modal]")).to_be_hidden()

    page.locator("form.recovered-data-form button[type=submit]").click()
    step = page.locator("[data-transmission-step]")
    expect(page.locator("[data-transmission-heading]")).to_have_text("Uploading field data")
    expect(step).to_contain_text("Uploading renamed.bin")
    expect(page.locator("[data-transmission-heading]")).to_have_text(
        "Processing field data", timeout=10_000
    )

    expect_transmission_outcome_heading(page, "Data", "Accepted")
    dismiss_data_accepted_reload_mission(page)
    expect_mission_page_status(page, "completed")
    page.locator("aside.recover summary").click()
    expect(page.locator(".recovered-data__filename")).to_have_text(BETA_FILE_FILENAME)
    download_link = page.locator(".recovered-data__download")
    expect(download_link).to_be_visible()
    expect(download_link).to_have_attribute("href", "/agent/missions/es-beta/recovered-file")
    with page.expect_download() as download_info:
        download_link.click()
    download = download_info.value
    assert download.suggested_filename == BETA_FILE_FILENAME
    downloaded = download.path()
    assert downloaded is not None
    assert downloaded.read_bytes() == BETA_FILE_PAYLOAD


def test_gamma_accepts_a_text_file(page: Page, live_app: LiveApp, login_as) -> None:
    """Gamma is a file mission whose answer file is ordinary text."""
    open_mission(page, live_app.base_url, login_as, "alice", "es-gamma")

    expect(page.locator("#recovered-data-input")).to_have_count(0)
    attach_mission_file(page, "notes.txt", GAMMA_FILE_PAYLOAD)
    page.locator("form.recovered-data-form button[type=submit]").click()
    expect_transmission_outcome_heading(page, "Data", "Accepted")
    dismiss_data_accepted_reload_mission(page)
    expect_mission_page_status(page, "completed")
    page.locator("aside.recover summary").click()
    expect(page.locator(".recovered-data__filename")).to_have_text(GAMMA_FILE_FILENAME)


def test_wrong_upload_keeps_attachment_and_remove_clears_it(
    page: Page, live_app: LiveApp, login_as
) -> None:
    """A wrong file fails verification, stays attached, and Remove detaches it."""
    open_mission(page, live_app.base_url, login_as, "alice", "es-beta")

    attach_mission_file(page, "wrong.bin", b"WRONG")
    page.locator("form.recovered-data-form button[type=submit]").click()
    expect_transmission_outcome_heading(page, "Verification", "Failed")
    dismiss_transmission_modal_ok(page)

    expect_mission_page_status(page, "active")
    expect(page.locator(".recover__upload-status")).to_contain_text("wrong.bin")
    page.locator(".recover__upload-remove").click()
    expect(page.locator(".recover__upload-status")).to_be_hidden()
    expect(page.locator(".recover__upload-btn")).to_have_text("Upload file")


def test_submit_without_file_is_refused(page: Page, live_app: LiveApp, login_as) -> None:
    open_mission(page, live_app.base_url, login_as, "alice", "es-beta")

    page.locator("form.recovered-data-form button[type=submit]").click()
    expect(page.locator(".recover__upload-status")).to_contain_text("Attach a file")
    expect(page.locator("[data-transmission-modal]")).to_be_hidden()


def test_oversized_upload_is_refused(page: Page, live_app: LiveApp, login_as) -> None:
    """Files over the size cap are refused on attach and never submitted."""
    open_mission(page, live_app.base_url, login_as, "alice", "es-beta")

    attach_mission_file(page, "huge.bin", b"x" * (3 * 1024 * 1024 + 1))
    expect(page.locator(".recover__upload-status")).to_contain_text("3 MB or smaller")
    expect(page.locator(".recover__upload-remove")).to_be_hidden()


def test_text_mission_has_no_upload_band(page: Page, live_app: LiveApp, login_as) -> None:
    open_mission(page, live_app.base_url, login_as, "charlie", "es-alpha")

    expect(page.locator("#recovered-data-input")).to_be_visible()
    expect(page.locator(".recover__upload-btn")).to_have_count(0)
    expect(page.locator("form.recovered-data-form")).to_have_attribute(
        "data-submission-kind", "text"
    )
