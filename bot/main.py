"""Bot entry point."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from . import db
from .config import load_config
from .handlers import duties, log, start, stats
from .scheduler import setup_scheduler, shutdown_scheduler


async def _set_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Главное меню"),
        BotCommand(command="help", description="Справка"),
        BotCommand(command="log", description="Логировать обязанность"),
        BotCommand(command="duties", description="Список обязанностей"),
        BotCommand(command="add_duty", description="Добавить обязанность"),
        BotCommand(command="week", description="Моя статистика за неделю"),
        BotCommand(command="my", description="Моя статистика за 30 дней"),
        BotCommand(command="allweek", description="Общая статистика за неделю"),
        BotCommand(command="cancel", description="Отмена"),
    ]
    await bot.set_my_commands(commands)


async def run() -> None:
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    db.init_db()

    bot = Bot(token=config.bot_token, parse_mode=ParseMode.HTML)
    bot["config"] = config

    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    dp.include_router(start.router)
    dp.include_router(log.router)
    dp.include_router(duties.router)
    dp.include_router(stats.router)

    await bot.delete_webhook(drop_pending_updates=True)
    await _set_commands(bot)

    loop = asyncio.get_running_loop()
    setup_scheduler(bot, config, loop)

    try:
        await dp.start_polling(bot)
    finally:
        shutdown_scheduler()
        await bot.session.close()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":  # pragma: no cover
    main()
