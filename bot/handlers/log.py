"""Logging duties via inline keyboards."""

from __future__ import annotations

from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .. import db, texts
from ..keyboards import PAGE_SIZE, build_duties_keyboard

from ..config import Config

router = Router()


async def send_log_keyboard(message: Message, page: int = 0) -> None:
    bot = message.bot
    db.get_or_create_user(message.from_user)
    total = db.count_duties()
    if total == 0:
        await message.answer(texts.NO_DUTIES_TEXT)
        return
    offset = page * PAGE_SIZE
    duties = db.list_duties(offset=offset, limit=PAGE_SIZE)
    keyboard = build_duties_keyboard(duties, page, total)
    await message.answer("Выберите обязанность:", reply_markup=keyboard)


@router.message(Command("log"))
async def handle_log_command(message: Message) -> None:
    await send_log_keyboard(message)


@router.callback_query(F.data.startswith("page:"))
async def handle_page(callback: CallbackQuery) -> None:
    page_str = callback.data.split(":", 1)[1]
    try:
        page = int(page_str)
    except ValueError:
        await callback.answer()
        return
    await callback.answer()
    await send_log_keyboard(callback.message, page)


@router.callback_query(F.data == "cancel")
async def handle_cancel(callback: CallbackQuery) -> None:
    await callback.answer(texts.CANCELLED_TEXT, show_alert=False)
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)


def _format_logged_message(duty: dict[str, object], user: dict[str, object]) -> str:
    name = duty["name"]
    points = duty["points"]
    display = texts.display_name(user)
    return (
        "✅ Залогировано\n"
        f"— Обязанность: {name}\n"
        f"— Баллы: +{points}\n"
        f"— Кому: {display}"
    )


@router.callback_query(F.data.startswith("log:"))
async def handle_log(callback: CallbackQuery) -> None:
    if not callback.message:
        await callback.answer()
        return

    config: Config = callback.message.bot["config"]
    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer()
        return
    _, duty_id_str, page_str = parts
    try:
        duty_id = int(duty_id_str)
        page = int(page_str)
    except ValueError:
        await callback.answer()
        return

    duty = db.get_duty(duty_id)
    if not duty:
        await callback.answer(texts.DUTY_NOT_FOUND_TEXT, show_alert=True)
        await send_log_keyboard(callback.message, 0)
        return

    user = db.get_or_create_user(callback.from_user)
    now = datetime.now(config.timezone)
    db.log_duty(user_id=user["id"], duty_id=duty_id, logged_at=now)

    await callback.answer("Залогировано")
    await callback.message.answer(_format_logged_message(duty, user))

    total = db.count_duties()
    if total == 0:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(texts.NO_DUTIES_TEXT)
        return
    offset = page * PAGE_SIZE
    duties = db.list_duties(offset=offset, limit=PAGE_SIZE)
    keyboard = build_duties_keyboard(duties, page, total)
    await callback.message.edit_reply_markup(reply_markup=keyboard)


__all__ = ["router", "send_log_keyboard"]
