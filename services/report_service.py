from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from typing import Iterable

from sqlalchemy import func

from database import db
from models import AggregateMonthly, Event, User


def get_student_summary(student_id: str, end_date: date | None = None) -> dict:
    query = Event.query.filter(Event.student_id == student_id)
    if end_date:
        query = query.filter(Event.date <= end_date)
    events = query.all()

    total_positive = sum(event.points for event in events if event.points > 0)
    total_negative = sum(event.points for event in events if event.points < 0)
    net = total_positive + total_negative

    return {
        "total_positive": total_positive,
        "total_negative": total_negative,
        "net": net,
        "events": events,
    }


def get_student_calendar(student_id: str, start: date, end: date) -> dict:
    events = (
        Event.query.filter(Event.student_id == student_id)
        .filter(Event.date >= start)
        .filter(Event.date <= end)
        .order_by(Event.date.asc())
        .all()
    )

    calendar_map: dict[date, list[Event]] = defaultdict(list)
    for event in events:
        calendar_map[event.date].append(event)
    return calendar_map


def get_student_monthly_trend(student_id: str) -> list[dict]:
    rows = (
        AggregateMonthly.query.filter_by(student_id=student_id)
        .order_by(AggregateMonthly.year_month)
        .all()
    )
    return [
        {
            "year_month": row.year_month,
            "positive": row.sum_positive,
            "negative": row.sum_negative,
            "net": row.net,
        }
        for row in rows
    ]


def get_student_weekday_breakdown(student_id: str) -> dict[str, Counter]:
    events = Event.query.filter_by(student_id=student_id, event_type="DEMERIT").all()
    counts: dict[str, Counter] = defaultdict(Counter)
    for event in events:
        weekday = event.date.strftime("%A")
        counts[weekday][event.category] += 1
    return counts


def get_category_distribution(student_id: str, event_type: str) -> Counter:
    events = Event.query.filter_by(student_id=student_id, event_type=event_type).all()
    counter: Counter = Counter()
    for event in events:
        counter[event.category] += abs(event.points)
    return counter


def get_class_overview(advisor_class: str) -> dict:
    if not advisor_class:
        return {"students": [], "totals": {"positive": 0, "negative": 0, "net": 0}, "distribution": []}

    users = User.query.filter(User.advisor_class == advisor_class).all()
    student_ids = [user.student_id for user in users if user.student_id]

    aggregates = (
        db.session.query(
            AggregateMonthly.student_id,
            func.sum(AggregateMonthly.sum_positive).label("positive"),
            func.sum(AggregateMonthly.sum_negative).label("negative"),
            func.sum(AggregateMonthly.net).label("net"),
        )
        .filter(AggregateMonthly.student_id.in_(student_ids))
        .group_by(AggregateMonthly.student_id)
        .all()
    )

    totals = {
        "positive": sum(row.positive or 0 for row in aggregates),
        "negative": sum(row.negative or 0 for row in aggregates),
        "net": sum(row.net or 0 for row in aggregates),
    }

    distribution = [row.net or 0 for row in aggregates]

    student_rows = [
        {
            "name": user.name,
            "student_id": user.student_id,
            "net": next((row.net for row in aggregates if row.student_id == user.student_id), 0),
        }
        for user in users
    ]

    return {
        "students": student_rows,
        "totals": totals,
        "distribution": distribution,
    }
