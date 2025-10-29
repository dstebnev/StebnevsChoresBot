"""Application configuration parsing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import os
from zoneinfo import ZoneInfo


@dataclass(slots=True)
class Config:
    """Runtime configuration loaded from environment variables."""

    bot_token: str
    admin_usernames: list[str]
    report_chat_ids: list[str]
    timezone: ZoneInfo
    weekly_report_dow: str
    weekly_report_hour: int


def _split_csv(value: str) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def load_config(env_path: Optional[Path] = None) -> Config:
    """Load configuration from the provided .env file or environment."""

    if env_path is None:
        env_path = Path(".env")

    load_dotenv(env_path)

    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        raise RuntimeError("BOT_TOKEN must be set in environment")

    timezone_name = os.getenv("TIMEZONE", "UTC")
    try:
        timezone = ZoneInfo(timezone_name)
    except Exception as exc:  # pragma: no cover - zoneinfo validation
        raise RuntimeError(f"Invalid TIMEZONE value: {timezone_name}") from exc

    admin_usernames = _split_csv(os.getenv("ADMIN_USERNAMES", ""))
    report_chat_ids = _split_csv(os.getenv("REPORT_CHAT_IDS", ""))

    weekly_report_dow = os.getenv("WEEKLY_REPORT_DOW", "sun").lower()
    if weekly_report_dow not in {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}:
        raise RuntimeError("WEEKLY_REPORT_DOW must be one of mon..sun")

    weekly_report_hour_raw = os.getenv("WEEKLY_REPORT_HOUR", "20")
    try:
        weekly_report_hour = int(weekly_report_hour_raw)
    except ValueError as exc:  # pragma: no cover - validation
        raise RuntimeError("WEEKLY_REPORT_HOUR must be an integer") from exc

    if not 0 <= weekly_report_hour <= 23:
        raise RuntimeError("WEEKLY_REPORT_HOUR must be between 0 and 23")

    return Config(
        bot_token=bot_token,
        admin_usernames=admin_usernames,
        report_chat_ids=report_chat_ids,
        timezone=timezone,
        weekly_report_dow=weekly_report_dow,
        weekly_report_hour=weekly_report_hour,
    )


__all__ = ["Config", "load_config"]
