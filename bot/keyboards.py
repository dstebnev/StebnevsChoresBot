"""Keyboard builders for the chores bot."""

from __future__ import annotations

from math import ceil

from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

PAGE_SIZE = 8


def main_menu(is_admin: bool) -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="Логировать")],
        [KeyboardButton(text="Моя неделя"), KeyboardButton(text="Мои 30 дней")],
        [KeyboardButton(text="Список обязанностей")],
    ]
    if is_admin:
        buttons.append([KeyboardButton(text="Добавить обязанность")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def build_duties_keyboard(duties: list[dict[str, int]], page: int, total: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for duty in duties:
        builder.button(
            text=f"{duty['name']} ({duty['points']})",
            callback_data=f"log:{duty['id']}:{page}",
        )
    builder.adjust(1)

    pages = ceil(total / PAGE_SIZE) if total else 1
    navigation = []
    if pages > 1:
        if page > 0:
            navigation.append(("⟨ Назад", f"page:{page - 1}"))
        if page < pages - 1:
            navigation.append(("Далее ⟩", f"page:{page + 1}"))
    navigation.append(("Отмена", "cancel"))

    for text, callback in navigation:
        builder.button(text=text, callback_data=callback)

    builder.adjust(1)
    return builder.as_markup()


__all__ = ["main_menu", "build_duties_keyboard", "PAGE_SIZE"]
