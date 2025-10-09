from __future__ import annotations

import calendar
import csv
import io
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable

import pandas as pd

from database import db
from models import AggregateMonthly, Event, Upload
from notifier import notifier

REQUIRED_DISCIPLINE_COLUMNS = {
    "date",
    "student_id",
    "category",
    "subcategory",
    "points_negative",
    "reason",
    "issuer",
}

REQUIRED_MERIT_COLUMNS = {
    "date",
    "student_id",
    "category",
    "subcategory",
    "points_positive",
    "reason",
    "issuer",
}


class UploadValidationError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class UploadResult:
    processed: int
    errors: list[str]
    duplicates: list[int]


def _load_dataframe(file_storage) -> pd.DataFrame:
    filename = file_storage.filename or ""
    if filename.lower().endswith(".csv"):
        return pd.read_csv(file_storage)
    return pd.read_excel(file_storage)


def _ensure_columns(df: pd.DataFrame, required: set[str]) -> None:
    missing = required - set(df.columns)
    if missing:
        raise UploadValidationError([f"Missing columns: {', '.join(sorted(missing))}"])


def _parse_date(value) -> date:
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    return datetime.strptime(str(value), "%Y-%m-%d").date()


def _normalize_row(row: pd.Series, event_type: str) -> dict:
    points_column = "points_positive" if event_type == "MERIT" else "points_negative"
    points_value = int(row.get(points_column, 0))
    if event_type == "DEMERIT" and points_value > 0:
        points_value = -points_value

    return {
        "date": _parse_date(row["date"]),
        "student_id": str(row["student_id"]).strip(),
        "event_type": event_type,
        "category": str(row["category"]).strip(),
        "subcategory": str(row.get("subcategory", "") or "").strip(),
        "points": points_value,
        "reason": str(row.get("reason", "") or "").strip(),
        "issuer": str(row.get("issuer", "") or "").strip(),
    }


def process_upload(file_storage, uploader, event_type: str) -> UploadResult:
    df = _load_dataframe(file_storage)
    required_columns = (
        REQUIRED_MERIT_COLUMNS if event_type == "MERIT" else REQUIRED_DISCIPLINE_COLUMNS
    )
    _ensure_columns(df, required_columns)

    errors: list[str] = []
    duplicates: list[int] = []
    processed_rows = 0
    upload = Upload(
        uploader_id=uploader.id,
        role_type=uploader.role,
        file_name=file_storage.filename or "upload",
        file_type="MERIT" if event_type == "MERIT" else "DEMERIT",
        status="PROCESSING",
    )
    db.session.add(upload)
    db.session.flush()

    for idx, row in df.iterrows():
        try:
            normalized = _normalize_row(row, event_type)
        except Exception as exc:  # pragma: no cover - defensive
            errors.append(f"Row {idx + 2}: {exc}")
            continue

        if not normalized["student_id"]:
            errors.append(f"Row {idx + 2}: Missing student_id")
            continue

        if Event.query.filter_by(
            date=normalized["date"],
            student_id=normalized["student_id"],
            category=normalized["category"],
            points=normalized["points"],
            issuer=normalized["issuer"],
        ).first():
            duplicates.append(idx + 2)
            continue

        event = Event(**normalized, source_file_id=upload.id)
        db.session.add(event)
        processed_rows += 1

    upload.rows_processed = processed_rows
    upload.rows_error = len(errors)
    upload.status = "COMPLETED" if not errors else "COMPLETED_WITH_ERRORS"
    upload.error_report = json.dumps(errors, ensure_ascii=False)
    db.session.add(upload)
    db.session.commit()

    recompute_aggregates()
    notifier.notify("events.updated", {"upload_id": upload.id})

    return UploadResult(processed=processed_rows, errors=errors, duplicates=duplicates)


def recompute_aggregates() -> None:
    AggregateMonthly.query.delete(synchronize_session=False)
    db.session.commit()

    aggregates: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"sum_positive": 0, "sum_negative": 0, "net": 0}
    )

    events: Iterable[Event] = Event.query.all()
    for event in events:
        year_month = event.date.strftime("%Y-%m")
        key = (event.student_id, year_month)
        aggregate = aggregates[key]
        if event.points >= 0:
            aggregate["sum_positive"] += event.points
        else:
            aggregate["sum_negative"] += event.points
        aggregate["net"] += event.points

    for (student_id, year_month), values in aggregates.items():
        db.session.add(
            AggregateMonthly(
                student_id=student_id,
                year_month=year_month,
                sum_positive=values["sum_positive"],
                sum_negative=values["sum_negative"],
                net=values["net"],
            )
        )

    db.session.commit()
    notifier.notify("aggregates.recomputed", {})


def export_events_to_csv(events: Iterable[Event]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "date",
            "student_id",
            "type",
            "category",
            "subcategory",
            "points",
            "reason",
            "issuer",
        ]
    )
    for event in events:
        writer.writerow(
            [
                event.date.isoformat(),
                event.student_id,
                event.event_type,
                event.category,
                event.subcategory,
                event.points,
                event.reason,
                event.issuer,
            ]
        )

    return output.getvalue()


def get_month_range(year: int, month: int) -> tuple[date, date]:
    _, last_day = calendar.monthrange(year, month)
    start = date(year, month, 1)
    end = date(year, month, last_day)
    return start, end
