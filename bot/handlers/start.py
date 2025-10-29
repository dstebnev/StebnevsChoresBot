"""Start/help handlers and main menu."""

from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from .. import db, texts
from ..config import Config
from ..keyboards import main_menu

logger = logging.getLogger(__name__)

router = Router()


def is_admin(username: str | None, config: Config) -> bool:
    if not username:
        return False
    normalized = username.lower()
    return any(normalized == admin.lower() for admin in config.admin_usernames)


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    bot = message.bot
    config: Config = bot["config"]
    user = db.get_or_create_user(message.from_user)
    menu = main_menu(is_admin=is_admin(message.from_user.username, config))
    await message.answer(texts.START_TEXT, reply_markup=menu)


@router.message(Command("help"))
async def handle_help(message: Message) -> None:
    db.get_or_create_user(message.from_user)
    await message.answer(texts.HELP_TEXT)


@router.message(lambda m: m.text == "Список обязанностей")
async def handle_list_button(message: Message) -> None:
    from .duties import send_duties_list

    await send_duties_list(message)


@router.message(lambda m: m.text == "Логировать")
async def handle_log_button(message: Message) -> None:
    from .log import send_log_keyboard

    await send_log_keyboard(message)


@router.message(lambda m: m.text == "Моя неделя")
async def handle_week_button(message: Message) -> None:
    from .stats import send_week_stats

    await send_week_stats(message)


@router.message(lambda m: m.text == "Мои 30 дней")
async def handle_my_button(message: Message) -> None:
    from .stats import send_30d_stats

    await send_30d_stats(message)


@router.message(lambda m: m.text == "Добавить обязанность")
async def handle_add_button(message: Message, state: FSMContext) -> None:
    from .duties import start_add_duty

    await start_add_duty(message, state)


__all__ = ["router", "is_admin"]
