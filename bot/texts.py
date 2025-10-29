"""Static texts used across the bot."""

from __future__ import annotations

HELP_TEXT = (
    "Привет! Я бот для учёта домашних дел.\n\n"
    "Команды:\n"
    "/start — меню и помощь\n"
    "/help — эта справка\n"
    "/log — логировать обязанность\n"
    "/duties — список обязанностей\n"
    "/add_duty — добавить обязанность (админам)\n"
    "/week — моя статистика за неделю\n"
    "/my — моя статистика за 30 дней\n"
    "/allweek — общая статистика за неделю (админам)\n"
    "/cancel — отменить добавление обязанности"
)

START_TEXT = (
    "Привет! Я помогу вести учёт домашних обязанностей.\n\n"
    "Нажмите «Логировать», чтобы отметить выполненную задачу."
)

NO_DUTIES_TEXT = (
    "Список обязанностей пуст. Попросите администратора добавить их командой /add_duty."
)

DUTY_EXISTS_TEXT = "Обязанность с таким названием уже есть."
DUTY_CREATED_TEXT = "Обязанность добавлена."
NO_PERMISSION_TEXT = "Нет прав для этой команды."
CANCELLED_TEXT = "Действие отменено."
DUTY_NOT_FOUND_TEXT = "Обязанность не найдена, обновите список."


def display_name(user: dict[str, object]) -> str:
    username = user.get("username")
    if username:
        return f"@{username}"
    first_name = user.get("first_name") or ""
    last_name = user.get("last_name") or ""
    full = (str(first_name).strip() + " " + str(last_name).strip()).strip()
    return full or str(user.get("id"))


__all__ = [
    "HELP_TEXT",
    "START_TEXT",
    "NO_DUTIES_TEXT",
    "DUTY_EXISTS_TEXT",
    "DUTY_CREATED_TEXT",
    "NO_PERMISSION_TEXT",
    "CANCELLED_TEXT",
    "DUTY_NOT_FOUND_TEXT",
    "display_name",
]
