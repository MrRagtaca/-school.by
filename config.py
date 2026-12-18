"""Загрузка конфигурации из .env. Секреты не хардкодим."""
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
SCHOOLS_LOGIN = os.getenv("SCHOOLS_LOGIN")
SCHOOLS_PASSWORD = os.getenv("SCHOOLS_PASSWORD")
FERNET_KEY = os.getenv("FERNET_KEY")

# Поддомен школы и pupil_id (взято из твоего HTML)
SCHOOL_SUBDOMAIN = "61minsk"
PUPIL_ID = "3944686"
BASE_URL = f"https://{SCHOOL_SUBDOMAIN}.schools.by"

# Текущая четверть (вторая) — quarter_id из твоего HTML
CURRENT_QUARTER_ID = 93

# Интервал синхронизации (сек): 3 часа
SYNC_INTERVAL = 3 * 60 * 60

# Путь к БД
DB_PATH = "school_bot.db"