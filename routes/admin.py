from __future__ import annotations

import json
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import current_user, login_required

from models import Upload
from services.event_service import process_upload
from services.settings_service import DEFAULT_SETTINGS, set_setting

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "downloads"


def _ensure_admin_role(role: str) -> None:
    if current_user.role != role and current_user.role not in {
        "admin_discipline",
        "admin_merit",
        "admin",
    }:
        abort(403)


@admin_bp.route("/uploads", methods=["GET", "POST"])
@login_required
def uploads():
    if current_user.role not in {"admin_discipline", "admin_merit", "admin"}:
        abort(403)

    if request.method == "POST":
        event_type = request.form.get("event_type", "MERIT")
        file_storage = request.files.get("file")
        if not file_storage:
            flash("파일을 선택해주세요.", "warning")
            return redirect(url_for("admin.uploads"))
        try:
            result = process_upload(file_storage, current_user, event_type)
            message = f"업로드가 완료되었습니다. 처리 {result.processed}건"
            if result.errors:
                message += f", 오류 {len(result.errors)}건"
            if result.duplicates:
                message += f", 잠재 중복 {len(result.duplicates)}건"
            flash(message, "success")
        except Exception as exc:  # pragma: no cover - user feedback
            flash(str(exc), "danger")

        return redirect(url_for("admin.uploads"))

    uploads = Upload.query.order_by(Upload.created_at.desc()).limit(50).all()
    return render_template("admin/uploads.html", uploads=uploads)


@admin_bp.route("/downloads/<string:filename>")
@login_required
def download_template(filename: str):
    if current_user.role not in {"admin_discipline", "admin_merit", "admin"}:
        abort(403)

    file_path = TEMPLATES_DIR / filename
    if not file_path.exists():
        abort(404)
    return send_file(file_path, as_attachment=True)


@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if current_user.role not in {"admin", "admin_discipline", "admin_merit"}:
        abort(403)

    if request.method == "POST":
        thresholds = {
            "high": int(request.form.get("threshold_high", -10)),
            "medium": int(request.form.get("threshold_medium", -5)),
        }
        set_setting("risk_thresholds", thresholds, actor_id=current_user.id)
        flash("위험 수준 임계값이 업데이트되었습니다.", "success")
        return redirect(url_for("admin.settings"))

    return render_template("admin/settings.html", defaults=DEFAULT_SETTINGS)


@admin_bp.route("/uploads/<int:upload_id>/errors")
@login_required
def upload_errors(upload_id: int):
    upload = Upload.query.get_or_404(upload_id)
    if current_user.role not in {"admin", upload.role_type}:
        abort(403)

    errors = json.loads(upload.error_report or "[]")
    return render_template("admin/upload_errors.html", upload=upload, errors=errors)
