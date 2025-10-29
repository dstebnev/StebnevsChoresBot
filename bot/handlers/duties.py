"""Handlers related to duties management."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from .. import db, texts
from ..config import Config
from .start import is_admin

router = Router()


class AddDutyStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_points = State()


async def send_duties_list(message: Message) -> None:
    db.get_or_create_user(message.from_user)
    total = db.count_duties()
    if total == 0:
        await message.answer(texts.NO_DUTIES_TEXT)
        return
    duties = db.list_duties(offset=0, limit=total)
    lines = ["📋 Обязанности:"]
    for idx, duty in enumerate(duties, start=1):
        lines.append(f"{idx}) {duty['name']} — {duty['points']}")
    await message.answer("\n".join(lines))


@router.message(Command("duties"))
async def handle_duties(message: Message) -> None:
    await send_duties_list(message)


async def start_add_duty(message: Message, state: FSMContext) -> None:
    bot = message.bot
    config: Config = bot["config"]
    db.get_or_create_user(message.from_user)
    if not is_admin(message.from_user.username, config):
        await message.answer(texts.NO_PERMISSION_TEXT)
        return
    await state.set_state(AddDutyStates.waiting_for_name)
    await message.answer("Введите название обязанности:")


@router.message(Command("add_duty"))
async def handle_add_duty(message: Message, state: FSMContext) -> None:
    bot = message.bot
    config: Config = bot["config"]
    db.get_or_create_user(message.from_user)
    if not is_admin(message.from_user.username, config):
        await message.answer(texts.NO_PERMISSION_TEXT)
        return
    await state.set_state(AddDutyStates.waiting_for_name)
    await message.answer("Введите название обязанности:")


@router.message(Command("cancel"))
async def handle_cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    if current:
        await state.clear()
        await message.answer(texts.CANCELLED_TEXT)


@router.message(AddDutyStates.waiting_for_name)
async def process_duty_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer("Название не может быть пустым, попробуйте ещё раз.")
        return
    await state.update_data(name=name)
    await state.set_state(AddDutyStates.waiting_for_points)
    await message.answer("Введите количество баллов (целое число ≥ 0):")


@router.message(AddDutyStates.waiting_for_points)
async def process_duty_points(message: Message, state: FSMContext) -> None:
    points_text = (message.text or "").strip()
    try:
        points = int(points_text)
    except ValueError:
        await message.answer("Баллы должны быть числом. Попробуйте снова:")
        return
    if points < 0:
        await message.answer("Баллы не могут быть отрицательными. Попробуйте снова:")
        return

    data = await state.get_data()
    name = data.get("name")
    config: Config = message.bot["config"]
    now = datetime.now(config.timezone)
    try:
        db.create_duty(name=name, points=points, created_at=now)
    except sqlite3.IntegrityError:
        await message.answer(texts.DUTY_EXISTS_TEXT)
        await state.clear()
        return

    await state.clear()
    await message.answer(texts.DUTY_CREATED_TEXT)


__all__ = ["router", "send_duties_list", "start_add_duty"]
