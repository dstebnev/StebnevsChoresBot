"""SQLite helper layer for the chores bot."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from aiogram import types

logger = logging.getLogger(__name__)

DB_PATH = Path("data/db.sqlite3")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

_CONNECTION: Optional[sqlite3.Connection] = None


def _get_connection() -> sqlite3.Connection:
    global _CONNECTION
    if _CONNECTION is None:
        _CONNECTION = sqlite3.connect(DB_PATH, check_same_thread=False)
        _CONNECTION.row_factory = sqlite3.Row
    return _CONNECTION


@contextmanager
def get_cursor():
    conn = _get_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        logger.exception("Database error, rolled back transaction")
        raise
    finally:
        cursor.close()


def init_db() -> None:
    """Initialize database schema and seed data."""

    with get_cursor() as cur:
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
              id INTEGER PRIMARY KEY,
              username TEXT,
              first_name TEXT,
              last_name TEXT,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS duties (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL UNIQUE,
              points INTEGER NOT NULL CHECK(points >= 0),
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS logs (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL REFERENCES users(id),
              duty_id INTEGER NOT NULL REFERENCES duties(id),
              logged_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_logs_user_time ON logs(user_id, logged_at);
            CREATE INDEX IF NOT EXISTS idx_logs_duty_time ON logs(duty_id, logged_at);
            """
        )

    seed_default_duties()


def seed_default_duties() -> None:
    defaults = [
        ("Мыть посуду", 3),
        ("Пылесос", 2),
        ("Мусор", 1),
    ]
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM duties")
        count = cur.fetchone()[0]
        if count:
            return
        now = datetime.utcnow().isoformat()
        cur.executemany(
            "INSERT INTO duties(name, points, created_at) VALUES(?, ?, ?)",
            [(name, points, now) for name, points in defaults],
        )
        logger.info("Seeded default duties")


def get_or_create_user(user: types.User) -> dict[str, Any]:
    with get_cursor() as cur:
        cur.execute("SELECT * FROM users WHERE id = ?", (user.id,))
        row = cur.fetchone()
        now = datetime.utcnow().isoformat()
        if row:
            if row["username"] != user.username or row["first_name"] != user.first_name or row["last_name"] != user.last_name:
                cur.execute(
                    "UPDATE users SET username=?, first_name=?, last_name=? WHERE id=?",
                    (user.username, user.first_name, user.last_name, user.id),
                )
            return dict(row)
        cur.execute(
            "INSERT INTO users(id, username, first_name, last_name, created_at) VALUES(?, ?, ?, ?, ?)",
            (user.id, user.username, user.first_name, user.last_name, now),
        )
        return {
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "created_at": now,
        }


def list_duties(offset: int, limit: int) -> list[dict[str, Any]]:
    with get_cursor() as cur:
        cur.execute(
            "SELECT id, name, points FROM duties ORDER BY name LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [dict(row) for row in cur.fetchall()]


def count_duties() -> int:
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM duties")
        (count,) = cur.fetchone()
        return int(count)


def create_duty(name: str, points: int, created_at: datetime) -> int:
    with get_cursor() as cur:
        cur.execute(
            "INSERT INTO duties(name, points, created_at) VALUES(?, ?, ?)",
            (name, points, created_at.isoformat()),
        )
        return cur.lastrowid


def get_duty(duty_id: int) -> Optional[dict[str, Any]]:
    with get_cursor() as cur:
        cur.execute("SELECT id, name, points FROM duties WHERE id = ?", (duty_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def log_duty(user_id: int, duty_id: int, logged_at: datetime) -> None:
    with get_cursor() as cur:
        cur.execute(
            "INSERT INTO logs(user_id, duty_id, logged_at) VALUES(?, ?, ?)",
            (user_id, duty_id, logged_at.isoformat()),
        )


def user_week_stats(user_id: int, start: datetime, end: datetime) -> dict[str, Any]:
    start_iso = start.isoformat()
    end_iso = end.isoformat()
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*) as cnt, COALESCE(SUM(d.points), 0) as points
            FROM logs l
            JOIN duties d ON d.id = l.duty_id
            WHERE l.user_id = ? AND l.logged_at BETWEEN ? AND ?
            """,
            (user_id, start_iso, end_iso),
        )
        row = cur.fetchone()
        count = row["cnt"] if row else 0
        points = row["points"] if row else 0

        cur.execute(
            """
            SELECT d.name, COUNT(*) as cnt, SUM(d.points) as points
            FROM logs l
            JOIN duties d ON d.id = l.duty_id
            WHERE l.user_id = ? AND l.logged_at BETWEEN ? AND ?
            GROUP BY l.duty_id
            ORDER BY cnt DESC, d.name
            LIMIT 5
            """,
            (user_id, start_iso, end_iso),
        )
        top = [dict(row) for row in cur.fetchall()]

    return {"count": count, "points": points, "top": top}


def user_30d_stats(user_id: int, now: datetime) -> dict[str, Any]:
    start = now - timedelta(days=30)
    return user_week_stats(user_id, start, now)


def all_week_stats(start: datetime, end: datetime) -> dict[str, Any]:
    start_iso = start.isoformat()
    end_iso = end.isoformat()
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT u.id, u.username, u.first_name, u.last_name,
                   COUNT(l.id) as cnt, COALESCE(SUM(d.points), 0) as points
            FROM users u
            LEFT JOIN logs l ON l.user_id = u.id AND l.logged_at BETWEEN ? AND ?
            LEFT JOIN duties d ON d.id = l.duty_id
            GROUP BY u.id
            HAVING cnt > 0 OR points > 0
            ORDER BY points DESC, cnt DESC
            """,
            (start_iso, end_iso),
        )
        per_user = [dict(row) for row in cur.fetchall()]

        cur.execute(
            """
            SELECT d.name, COUNT(*) as cnt, SUM(d.points) as points
            FROM logs l
            JOIN duties d ON d.id = l.duty_id
            WHERE l.logged_at BETWEEN ? AND ?
            GROUP BY l.duty_id
            ORDER BY cnt DESC, d.name
            """,
            (start_iso, end_iso),
        )
        top = [dict(row) for row in cur.fetchall()]

    return {"per_user": per_user, "top_duties": top}


def get_all_user_ids() -> list[int]:
    with get_cursor() as cur:
        cur.execute("SELECT id FROM users ORDER BY created_at")
        return [row[0] for row in cur.fetchall()]


__all__ = [
    "init_db",
    "get_or_create_user",
    "list_duties",
    "count_duties",
    "create_duty",
    "log_duty",
    "get_duty",
    "user_week_stats",
    "user_30d_stats",
    "all_week_stats",
    "get_all_user_ids",
]
