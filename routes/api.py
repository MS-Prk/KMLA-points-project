from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required

from models import Event
from services.event_service import export_events_to_csv
from services.report_service import get_student_summary

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/events")
@login_required
def events():
    student_id = request.args.get("student_id")
    if current_user.role == "student":
        student_id = current_user.student_id
    elif current_user.role == "advisor":
        if not student_id or not student_id.startswith(current_user.advisor_class or ""):
            abort(403)

    query = Event.query
    if student_id:
        query = query.filter(Event.student_id == student_id)

    start = request.args.get("start")
    end = request.args.get("end")
    if start:
        query = query.filter(Event.date >= date.fromisoformat(start))
    if end:
        query = query.filter(Event.date <= date.fromisoformat(end))

    events = query.order_by(Event.date.desc()).limit(500).all()
    return jsonify(
        [
            {
                "date": event.date.isoformat(),
                "type": event.event_type,
                "category": event.category,
                "subcategory": event.subcategory,
                "points": event.points,
                "reason": event.reason,
                "issuer": event.issuer,
            }
            for event in events
        ]
    )


@api_bp.route("/events/export")
@login_required
def export_events():
    student_id = request.args.get("student_id")
    if current_user.role == "student":
        student_id = current_user.student_id
    elif current_user.role == "advisor":
        if not student_id or not student_id.startswith(current_user.advisor_class or ""):
            abort(403)

    query = Event.query
    if student_id:
        query = query.filter(Event.student_id == student_id)

    csv_data = export_events_to_csv(query.order_by(Event.date.desc()).all())
    return (
        csv_data,
        200,
        {
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": "attachment; filename=events.csv",
        },
    )


@api_bp.route("/summary")
@login_required
def summary():
    student_id = request.args.get("student_id")
    if current_user.role == "student":
        student_id = current_user.student_id
    elif current_user.role == "advisor":
        if not student_id or not student_id.startswith(current_user.advisor_class or ""):
            abort(403)
    elif not student_id:
        abort(400)

    summary = get_student_summary(student_id)
    return jsonify(summary)
