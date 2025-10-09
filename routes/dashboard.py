from __future__ import annotations

from calendar import monthrange
from datetime import date

from flask import Blueprint, abort, jsonify, render_template, request
from flask_login import current_user, login_required

from models import Event, User
from services.report_service import (
    get_category_distribution,
    get_class_overview,
    get_student_calendar,
    get_student_monthly_trend,
    get_student_summary,
    get_student_weekday_breakdown,
)
from services.settings_service import get_cached_settings

dashboard_bp = Blueprint("dashboard", __name__)


def _get_student_id_for_user(user: User) -> str | None:
    if user.role == "student":
        return user.student_id
    return None


@dashboard_bp.route("/")
@login_required
def index():
    student_id = _get_student_id_for_user(current_user)
    advisor_view = None

    if current_user.role == "advisor":
        advisor_view = get_class_overview(current_user.advisor_class or "")

    summary = None
    if student_id:
        summary = get_student_summary(student_id)

    settings = get_cached_settings()
    return render_template(
        "dashboard/index.html",
        summary=summary,
        advisor_view=advisor_view,
        settings=settings,
    )


@dashboard_bp.route("/calendar")
@login_required
def calendar_view():
    student_id = _get_student_id_for_user(current_user)
    if not student_id:
        abort(403)

    today = date.today()
    start = date(today.year, today.month, 1)
    last_day = monthrange(today.year, today.month)[1]
    end = date(today.year, today.month, last_day)
    calendar_map = get_student_calendar(student_id, start, end)
    calendar_days = [
        {
            "date": date(today.year, today.month, day),
            "events": calendar_map.get(date(today.year, today.month, day), []),
        }
        for day in range(1, last_day + 1)
    ]
    return render_template(
        "dashboard/calendar.html",
        calendar_days=calendar_days,
        student_id=student_id,
        month=today,
    )


@dashboard_bp.route("/analytics")
@login_required
def analytics_view():
    student_id = _get_student_id_for_user(current_user)
    if not student_id:
        abort(403)

    monthly = get_student_monthly_trend(student_id)
    weekday = get_student_weekday_breakdown(student_id)
    merits = get_category_distribution(student_id, "MERIT")
    demerits = get_category_distribution(student_id, "DEMERIT")
    return render_template(
        "dashboard/analytics.html",
        monthly=monthly,
        weekday=weekday,
        merits=merits,
        demerits=demerits,
    )


@dashboard_bp.route("/table")
@login_required
def table_view():
    student_id = _get_student_id_for_user(current_user)
    query = Event.query

    if student_id:
        query = query.filter(Event.student_id == student_id)
    elif current_user.role == "advisor":
        query = query.filter(Event.student_id.like(f"{current_user.advisor_class}%"))
    else:
        query = query.limit(500)

    events = query.order_by(Event.date.desc()).all()
    return render_template("dashboard/table.html", events=events)


@dashboard_bp.route("/api/student-summary")
@login_required
def api_student_summary():
    student_id = request.args.get("student_id")
    if current_user.role == "student":
        student_id = current_user.student_id
    elif current_user.role == "advisor":
        if not student_id or not student_id.startswith(current_user.advisor_class or ""):
            abort(403)
    elif not student_id:
        abort(400)

    summary = get_student_summary(student_id)
    return jsonify(
        {
            "positive": summary["total_positive"],
            "negative": summary["total_negative"],
            "net": summary["net"],
        }
    )
