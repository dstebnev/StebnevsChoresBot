"""Statistics handlers."""

from __future__ import annotations

from datetime import datetime, timedelta

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from .. import db, texts
from ..config import Config
from .start import is_admin

router = Router()


def _format_date(dt: datetime) -> str:
    return dt.strftime("%d.%m.%Y")


def _week_bounds(now: datetime) -> tuple[datetime, datetime]:
    start = now - timedelta(days=now.weekday())
    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, now


async def send_week_stats(message: Message) -> None:
    bot = message.bot
    config: Config = bot["config"]
    user = db.get_or_create_user(message.from_user)
    now = datetime.now(config.timezone)
    start, end = _week_bounds(now)
    stats = db.user_week_stats(user_id=user["id"], start=start, end=end)

    lines = [
        f"📈 Моя неделя (с {_format_date(start)} по {_format_date(end)})",
        f"— Выполнений: {stats['count']}",
        f"— Баллы: {stats['points']}",
        "",
        "Топ-5 обязанностей:",
    ]
    if stats["top"]:
        for idx, item in enumerate(stats["top"], start=1):
            lines.append(
                f"{idx}) {item['name']} — {item['cnt']} раз(а), {item['points']} баллов"
            )
    else:
        lines.append("— Пока нет данных")

    await message.answer("\n".join(lines))


async def send_30d_stats(message: Message) -> None:
    bot = message.bot
    config: Config = bot["config"]
    user = db.get_or_create_user(message.from_user)
    now = datetime.now(config.timezone)
    stats = db.user_30d_stats(user_id=user["id"], now=now)
    start = now - timedelta(days=30)
    lines = [
        f"📊 Мои 30 дней (с {_format_date(start)} по {_format_date(now)})",
        f"— Выполнений: {stats['count']}",
        f"— Баллы: {stats['points']}",
        "",
        "Топ обязанностей:",
    ]
    if stats["top"]:
        for idx, item in enumerate(stats["top"], start=1):
            lines.append(
                f"{idx}) {item['name']} — {item['cnt']} раз(а), {item['points']} баллов"
            )
    else:
        lines.append("— Пока нет данных")

    await message.answer("\n".join(lines))


@router.message(Command("week"))
async def handle_week(message: Message) -> None:
    await send_week_stats(message)


@router.message(Command("my"))
async def handle_my(message: Message) -> None:
    await send_30d_stats(message)


@router.message(Command("allweek"))
async def handle_allweek(message: Message) -> None:
    bot = message.bot
    config: Config = bot["config"]
    if not is_admin(message.from_user.username, config):
        await message.answer(texts.NO_PERMISSION_TEXT)
        return

    now = datetime.now(config.timezone)
    start, end = _week_bounds(now)
    stats = db.all_week_stats(start=start, end=end)

    lines = [f"🏆 Неделя (с {_format_date(start)} по {_format_date(end)})", "По пользователям:"]
    if stats["per_user"]:
        for user_row in stats["per_user"]:
            display = texts.display_name(user_row)
            lines.append(
                f"— {display}: {user_row['cnt']} задач, {user_row['points']} баллов"
            )
    else:
        lines.append("— Пока нет данных")

    lines.append("\nТоп обязанностей:")
    if stats["top_duties"]:
        for idx, item in enumerate(stats["top_duties"], start=1):
            lines.append(
                f"{idx}) {item['name']} — {item['cnt']} (баллы: {item['points']})"
            )
    else:
        lines.append("— Пока нет данных")

    await message.answer("\n".join(lines))


__all__ = ["router", "send_week_stats", "send_30d_stats"]
