# StebnevsChoresBot

Telegram-бот на Python для учёта домашних обязанностей двух пользователей.

## Требования

- Python 3.11+
- Установленные зависимости из `requirements.txt`
- Зарегистрированный Telegram Bot API токен

## Установка и запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # при необходимости
python -m bot
```

## Переменные окружения

Создайте файл `.env` в корне проекта со следующим содержимым:

```
BOT_TOKEN=ваш_токен
ADMIN_USERNAMES=danya_username,ksyusha_admin
REPORT_CHAT_IDS=
TIMEZONE=Europe/Moscow
WEEKLY_REPORT_DOW=sun
WEEKLY_REPORT_HOUR=20
```

## Основные команды бота

- `/start` — приветствие и кнопки быстрого доступа
- `/help` — список команд
- `/log` — логирование обязанностей
- `/duties` — список обязанностей
- `/add_duty` — добавление обязанности (для администраторов)
- `/week` — личная статистика за текущую неделю
- `/my` — личная статистика за 30 дней
- `/allweek` — общая статистика за неделю (для администраторов)
- `/cancel` — отмена добавления обязанности

Бот автоматически создаёт базу данных SQLite в `data/db.sqlite3` и запускает еженедельный отчёт по расписанию.
