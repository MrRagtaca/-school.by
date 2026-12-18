"""Асинхронная SQLite-база: хранение оценок и состояния синхронизации."""
import aiosqlite
from config import DB_PATH


async def init_db():
    """Создаёт таблицы, если их нет. Вызывается один раз при старте."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS marks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                value TEXT NOT NULL,
                date TEXT NOT NULL,
                quarter_id INTEGER NOT NULL,
                UNIQUE(subject, value, date, quarter_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sync_state (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        await db.commit()


async def save_marks(marks: list[dict], quarter_id: int):
    """Сохраняет пачку оценок. Дубликаты игнорируются (UNIQUE)."""
    async with aiosqlite.connect(DB_PATH) as db:
        for m in marks:
            await db.execute(
                "INSERT OR IGNORE INTO marks (subject, value, date, quarter_id) VALUES (?, ?, ?, ?)",
                (m["subject"], m["value"], m["date"], quarter_id),
            )
        await db.commit()


async def get_subjects(quarter_id: int) -> list[str]:
    """Список предметов, по которым есть оценки за четверть."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT DISTINCT subject FROM marks WHERE quarter_id = ? ORDER BY subject",
            (quarter_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [r[0] for r in rows]


async def get_marks_by_subject(subject: str, quarter_id: int) -> list[dict]:
    """Все оценки по предмету за четверть."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT value, date FROM marks WHERE subject = ? AND quarter_id = ? ORDER BY date",
            (subject, quarter_id),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def set_sync_time(timestamp: str):
    """Записывает время последней синхронизации."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO sync_state (key, value) VALUES ('last_sync', ?)",
            (timestamp,),
        )
        await db.commit()