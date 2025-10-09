from datetime import datetime

from sqlalchemy import UniqueConstraint

from flask_login import UserMixin

from database import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    login_id = db.Column(db.String(32), unique=True, nullable=False, index=True)
    name = db.Column(db.String(64), nullable=False)
    role = db.Column(db.String(32), nullable=False)
    student_id = db.Column(db.String(16), index=True)
    grade = db.Column(db.Integer)
    classroom = db.Column(db.String(16))
    advisor_class = db.Column(db.String(16))
    email = db.Column(db.String(120))
    password_hash = db.Column(db.String(255), nullable=False)
    is_first_login = db.Column(db.Boolean, default=True)

    students = db.relationship(
        "User",
        backref=db.backref("advisor", remote_side=[id]),
        primaryjoin="User.id==User.advisor_id",
        uselist=True,
    )
    advisor_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<User {self.login_id} ({self.role})>"


class Event(TimestampMixin, db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True)
    student_id = db.Column(db.String(16), nullable=False, index=True)
    event_type = db.Column(db.String(16), nullable=False)  # MERIT | DEMERIT
    category = db.Column(db.String(64), nullable=False)
    subcategory = db.Column(db.String(64))
    points = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.Text)
    issuer = db.Column(db.String(64))
    source_file_id = db.Column(db.Integer, db.ForeignKey("uploads.id"))

    __table_args__ = (
        UniqueConstraint(
            "date", "student_id", "category", "points", "issuer", name="uq_event_duplicate"
        ),
    )


class AggregateMonthly(TimestampMixin, db.Model):
    __tablename__ = "aggregates_monthly"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(16), nullable=False, index=True)
    year_month = db.Column(db.String(7), nullable=False, index=True)
    sum_positive = db.Column(db.Integer, default=0)
    sum_negative = db.Column(db.Integer, default=0)
    net = db.Column(db.Integer, default=0)

    __table_args__ = (
        UniqueConstraint("student_id", "year_month", name="uq_student_month"),
    )


class Upload(TimestampMixin, db.Model):
    __tablename__ = "uploads"

    id = db.Column(db.Integer, primary_key=True)
    uploader_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role_type = db.Column(db.String(32), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(16), nullable=False)
    rows_processed = db.Column(db.Integer, default=0)
    rows_error = db.Column(db.Integer, default=0)
    status = db.Column(db.String(32), default="PENDING")
    error_report = db.Column(db.Text)

    uploader = db.relationship("User", backref="uploads")


class Setting(TimestampMixin, db.Model):
    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(64), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=False)


class AuditLog(TimestampMixin, db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    action = db.Column(db.String(128), nullable=False)
    metadata = db.Column(db.Text)

    actor = db.relationship("User")
