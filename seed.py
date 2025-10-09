from __future__ import annotations

from datetime import date

from app import create_app
from database import db
from models import Event, User
from services.event_service import recompute_aggregates
from services.user_service import hash_password


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        users = [
            User(
                login_id="251023",
                name="정민",
                role="student",
                student_id="251023",
                grade=2,
                classroom="5",
                advisor_class="11-3",
                email="student@example.com",
                password_hash=hash_password("Temp1234!"),
            ),
            User(
                login_id="11-3",
                name="우정원",
                role="advisor",
                advisor_class="11-3",
                email="advisor@example.com",
                password_hash=hash_password("Temp1234!"),
            ),
            User(
                login_id="uploader1",
                name="벌점 담당자",
                role="admin_discipline",
                email="discipline@example.com",
                password_hash=hash_password("Temp1234!"),
            ),
            User(
                login_id="uploader2",
                name="상점 담당자",
                role="admin_merit",
                email="merit@example.com",
                password_hash=hash_password("Temp1234!"),
            ),
            User(
                login_id="sysadmin",
                name="시스템 관리자",
                role="admin",
                email="admin@example.com",
                password_hash=hash_password("Temp1234!"),
            ),
        ]
        db.session.add_all(users)

        events = [
            Event(
                date=date(2025, 3, 1),
                student_id="251023",
                event_type="MERIT",
                category="봉사",
                subcategory="도서관 정리",
                points=3,
                reason="도서 정리 봉사",
                issuer="자치부",
            ),
            Event(
                date=date(2025, 3, 3),
                student_id="251023",
                event_type="DEMERIT",
                category="지각",
                subcategory="조례 지각",
                points=-2,
                reason="조례 지각",
                issuer="생활지도부",
            ),
            Event(
                date=date(2025, 3, 8),
                student_id="251023",
                event_type="MERIT",
                category="학업",
                subcategory="수학 경시",
                points=5,
                reason="경시대회 수상",
                issuer="교무부",
            ),
        ]
        db.session.add_all(events)
        db.session.commit()

        recompute_aggregates()


if __name__ == "__main__":
    seed()
