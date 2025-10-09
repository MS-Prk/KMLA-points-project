from __future__ import annotations

import json
from functools import lru_cache

from database import db
from models import AuditLog, Setting
from notifier import notifier


DEFAULT_SETTINGS = {
    "risk_thresholds": {"high": -10, "medium": -5},
    "current_period": "semester",
    "category_colors": {
        "상점": "#4CAF50",
        "벌점": "#F44336",
    },
}


def _get_setting(key: str) -> str | None:
    setting = Setting.query.filter_by(key=key).first()
    return setting.value if setting else None


def get_cached_settings() -> dict:
    return _load_settings()


@lru_cache(maxsize=1)
def _load_settings() -> dict:
    settings = {}
    for key, default_value in DEFAULT_SETTINGS.items():
        value = _get_setting(key)
        settings[key] = json.loads(value) if value else default_value
    return settings


def set_setting(key: str, value, actor_id: int | None = None) -> None:
    setting = Setting.query.filter_by(key=key).first()
    payload = json.dumps(value, ensure_ascii=False)
    if setting:
        setting.value = payload
    else:
        setting = Setting(key=key, value=payload)
        db.session.add(setting)
    db.session.commit()
    _load_settings.cache_clear()

    if actor_id:
        db.session.add(
            AuditLog(actor_id=actor_id, action="settings_update", metadata=f"{key}={payload}")
        )
        db.session.commit()

    notifier.notify("settings.updated", {"key": key})
