"""APScheduler integration for weekly reports."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot
from apscheduler.schedulers.background import BackgroundScheduler

from . import db, texts
from .config import Config

logger = logging.getLogger(__name__)

scheduler: BackgroundScheduler | None = None


def _week_start(now: datetime) -> datetime:
    start = now - timedelta(days=now.weekday())
    return start.replace(hour=0, minute=0, second=0, microsecond=0)


async def _resolve_report_chats(bot: Bot, config: Config) -> list[int]:
    if config.report_chat_ids:
        result: list[int] = []
        for item in config.report_chat_ids:
            cleaned = item.strip()
            if not cleaned:
                continue
            if cleaned.lstrip("-").isdigit():
                result.append(int(cleaned))
                continue
            username = cleaned.lstrip("@")
            try:
                chat = await bot.get_chat(username)
                result.append(chat.id)
            except Exception:  # pragma: no cover - network errors
                logger.warning("Не удалось получить чат для %s", cleaned)
        return list(dict.fromkeys(result))
    return db.get_all_user_ids()


def _format_report_message(start: datetime, end: datetime, stats: dict[str, object]) -> str:
    lines = [f"🏆 Неделя (с {start.strftime('%d.%m.%Y')} по {end.strftime('%d.%m.%Y')})", "По пользователям:"]
    per_user = stats.get("per_user", [])
    if per_user:
        for user_row in per_user:
            display = texts.display_name(user_row)
            lines.append(
                f"— {display}: {user_row['cnt']} задач, {user_row['points']} баллов"
            )
    else:
        lines.append("— Пока нет данных")
    lines.append("\nТоп обязанностей:")
    top = stats.get("top_duties", [])
    if top:
        for idx, item in enumerate(top, start=1):
            lines.append(
                f"{idx}) {item['name']} — {item['cnt']} (баллы: {item['points']})"
            )
    else:
        lines.append("— Пока нет данных")
    return "\n".join(lines)


async def send_weekly_report(bot: Bot, config: Config) -> None:
    now = datetime.now(config.timezone)
    current_week_start = _week_start(now)
    previous_week_start = current_week_start - timedelta(days=7)
    previous_week_end = current_week_start - timedelta(microseconds=1)
    stats = db.all_week_stats(start=previous_week_start, end=previous_week_end)
    message = _format_report_message(previous_week_start, previous_week_end, stats)
    chat_ids = await _resolve_report_chats(bot, config)
    if not chat_ids:
        logger.info("Нет получателей для недельного отчёта")
        return
    for chat_id in chat_ids:
        try:
            await bot.send_message(chat_id, message)
        except Exception:  # pragma: no cover - network errors
            logger.exception("Не удалось отправить отчёт в чат %s", chat_id)


def setup_scheduler(bot: Bot, config: Config, loop: asyncio.AbstractEventLoop) -> BackgroundScheduler:
    global scheduler
    scheduler = BackgroundScheduler(timezone=config.timezone)

    def job_wrapper() -> None:
        asyncio.run_coroutine_threadsafe(send_weekly_report(bot, config), loop)

    scheduler.add_job(
        job_wrapper,
        "cron",
        day_of_week=config.weekly_report_dow,
        hour=config.weekly_report_hour,
        minute=0,
    )
    scheduler.start()
    logger.info(
        "Weekly report scheduled: %s at %02d:00",
        config.weekly_report_dow,
        config.weekly_report_hour,
    )
    return scheduler


def shutdown_scheduler() -> None:
    if scheduler and scheduler.running:
        scheduler.shutdown()


__all__ = ["setup_scheduler", "shutdown_scheduler", "send_weekly_report"]
