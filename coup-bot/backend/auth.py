"""Telegram WebApp initData validation."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl
from typing import Any, Optional


def validate_init_data(
    init_data: str,
    bot_token: str,
    max_age_sec: int = 86400,
) -> dict[str, Any]:
    """
    Validate Telegram.WebApp.initData per Bot API.
    Returns parsed fields including user dict.
    Raises ValueError on failure.
    """
    if not init_data:
        raise ValueError("Пустой initData")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise ValueError("Нет hash в initData")

    data_check = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(
        b"WebAppData", bot_token.encode(), hashlib.sha256
    ).digest()
    calculated = hmac.new(
        secret_key, data_check.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(calculated, received_hash):
        raise ValueError("Неверная подпись initData")

    auth_date = int(parsed.get("auth_date", "0"))
    if max_age_sec and time.time() - auth_date > max_age_sec:
        raise ValueError("initData устарел")

    user_raw = parsed.get("user")
    user: Optional[dict[str, Any]] = json.loads(user_raw) if user_raw else None
    if not user or "id" not in user:
        raise ValueError("Нет user в initData")

    return {
        "user": user,
        "auth_date": auth_date,
        "query_id": parsed.get("query_id"),
        "start_param": parsed.get("start_param"),
    }


def dev_user_from_query(user_id: int, name: str) -> dict[str, Any]:
    """Local/dev bypass when TELEGRAM_BOT_TOKEN is unset or DEV_MODE=1."""
    return {
        "user": {
            "id": user_id,
            "first_name": name,
            "username": name.lower().replace(" ", "_"),
        },
        "auth_date": int(time.time()),
        "query_id": None,
        "start_param": None,
    }
