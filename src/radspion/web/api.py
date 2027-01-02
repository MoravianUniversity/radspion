"""JSON API blueprint."""

from flask import Blueprint, current_app, g, jsonify, request

from radspion.completion import COMPLETION_KIND_FILE, COMPLETION_KIND_TEXT, UPLOAD_MAX_BYTES
from radspion.web.guards import api_login_required

api_bp = Blueprint("api", __name__, url_prefix="/api")

INVALID_CLEARANCE_MESSAGE = "Command could not verify this clearance code against agency records."
INVALID_SUBMIT_MESSAGE = (
    "We received your transmission, but the recovered data does not match mission parameters."
)
MISSING_CODENAME_ERROR = "missing codename"


@api_bp.post("/clearance")
@api_login_required
def grant_clearance():
    """Grant clearance for matching missions (POST /api/clearance)."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "missing clearance_code"}), 400

    raw_code = payload.get("clearance_code")
    if not isinstance(raw_code, str) or not raw_code.strip():
        return jsonify({"error": "missing clearance_code"}), 400

    radspion = current_app.extensions["radspion"]
    result = radspion.grant_clearance(g.user.id, raw_code)
    if result.outcome == "invalid":
        return jsonify(
            {"outcome": "invalid", "message": INVALID_CLEARANCE_MESSAGE},
        )

    return jsonify(result.to_api_dict())


@api_bp.post("/codename")
@api_login_required
def update_codename():
    """Update the signed-in agent's codename (POST /api/codename)."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": MISSING_CODENAME_ERROR}), 400

    raw_codename = payload.get("codename")
    if not isinstance(raw_codename, str) or not raw_codename.strip():
        return jsonify({"error": MISSING_CODENAME_ERROR}), 400

    radspion = current_app.extensions["radspion"]
    result = radspion.update_codename(g.user.id, raw_codename)
    return jsonify(result.to_api_dict())


def _submit_response(result):
    if result is None:
        return jsonify({"error": "Not found"}), 404
    if result.outcome == "invalid":
        return jsonify({"outcome": "invalid", "message": INVALID_SUBMIT_MESSAGE})
    return jsonify(result.to_api_dict())


def _submit_text(radspion, user_id: int, slug: str):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "missing completion_data"}), 400

    raw_data = payload.get("completion_data")
    if not isinstance(raw_data, str) or not raw_data.strip():
        return jsonify({"error": "missing completion_data"}), 400

    return _submit_response(radspion.submit_mission_data(user_id, slug, raw_data))


def _submit_file(radspion, user_id: int, slug: str):
    uploaded = request.files.get("file")
    if uploaded is None:
        return jsonify({"error": "missing file"}), 400

    payload = uploaded.read()
    if not payload:
        return jsonify({"error": "missing file"}), 400
    if len(payload) > UPLOAD_MAX_BYTES:
        return jsonify({"error": "file too large"}), 413

    return _submit_response(radspion.submit_mission_file(user_id, slug, payload))


@api_bp.post("/missions/<slug>/submit")
@api_login_required
def submit_mission(slug: str):
    """Submit mission data or a recovered file (POST /api/missions/<slug>/submit)."""
    radspion = current_app.extensions["radspion"]
    kind = radspion.get_listed_submission_kind(g.user.id, slug)
    if kind is None:
        return jsonify({"error": "Not found"}), 404

    if kind == COMPLETION_KIND_TEXT:
        if request.files:
            return jsonify({"error": "missing completion_data"}), 400
        return _submit_text(radspion, g.user.id, slug)

    if kind == COMPLETION_KIND_FILE:
        if request.mimetype == "application/json":
            return jsonify({"error": "missing file"}), 400
        return _submit_file(radspion, g.user.id, slug)

    return jsonify({"error": "Not found"}), 404
