from __future__ import annotations

from datetime import datetime

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from database import db
from models import User
from notifier import notifier
from services.user_service import update_password, verify_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_id = request.form.get("login_id", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(login_id=login_id).first()
        if not user or not verify_password(password, user.password_hash):
            flash("아이디 또는 비밀번호가 올바르지 않습니다.", "danger")
            return render_template("auth/login.html")

        login_user(user)
        user.updated_at = datetime.utcnow()
        db.session.commit()

        if user.is_first_login:
            return redirect(url_for("auth.force_password_change"))
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current_password = request.form.get("current_password")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        if new_password != confirm_password:
            flash("새 비밀번호가 일치하지 않습니다.", "warning")
            return render_template("auth/change_password.html")

        if not verify_password(current_password, current_user.password_hash):
            flash("현재 비밀번호가 올바르지 않습니다.", "danger")
            return render_template("auth/change_password.html")

        update_password(current_user, new_password, actor=current_user)
        flash("비밀번호가 변경되었습니다.", "success")
        notifier.notify("users.password_changed", {"user_id": current_user.login_id})
        return redirect(url_for("dashboard.index"))

    return render_template("auth/change_password.html")


@auth_bp.route("/force-password-change", methods=["GET", "POST"])
@login_required
def force_password_change():
    if not current_user.is_first_login:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")
        if new_password != confirm_password:
            flash("비밀번호가 일치하지 않습니다.", "warning")
            return render_template("auth/force_password.html")

        update_password(current_user, new_password, actor=current_user)
        flash("비밀번호가 설정되었습니다.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/force_password.html")


@auth_bp.route("/events/stream")
@login_required
def events_stream():
    def event_stream():
        for message in notifier.listen():
            import json

            yield "data: " + json.dumps({"topic": message.topic, "payload": message.payload}, ensure_ascii=False) + "\n\n"

    return Response(event_stream(), mimetype="text/event-stream")
