from __future__ import annotations

import secrets
from typing import Iterable

from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models import AuditLog, Setting, User


def hash_password(password: str) -> str:
    method = current_app.config.get("PASSWORD_SCHEME", "pbkdf2:sha256")
    return generate_password_hash(password, method=method, salt_length=16)


def verify_password(password: str, hashed: str) -> bool:
    return check_password_hash(hashed, password)


def create_user(**kwargs) -> User:
    password = kwargs.pop("password", None)
    if password is None:
        password = secrets.token_urlsafe(8)
    user = User(**kwargs)
    user.password_hash = hash_password(password)
    db.session.add(user)
    return user


def bulk_create_users(users: Iterable[dict]) -> list[User]:
    created: list[User] = []
    for row in users:
        created.append(create_user(**row))
    db.session.commit()
    return created


def update_password(user: User, new_password: str, actor: User | None = None) -> None:
    user.password_hash = hash_password(new_password)
    user.is_first_login = False
    db.session.add(user)
    db.session.commit()

    if actor:
        db.session.add(
            AuditLog(
                actor_id=actor.id,
                action="password_change",
                metadata=f"Changed password for {user.login_id}",
            )
        )
        db.session.commit()


def get_risk_thresholds() -> dict:
    setting = Setting.query.filter_by(key="risk_thresholds").first()
    if not setting:
        return {"high": -10, "medium": -5}
    import json

    return json.loads(setting.value)
