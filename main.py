"""Telegram-бот: aiogram v3 + фоновая синхронизация."""
import asyncio
import logging
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.enums import ParseMode

from config import BOT_TOKEN, CURRENT_QUARTER_ID, SYNC_INTERVAL
from database import init_db, save_marks, get_subjects, get_marks_by_subject, set_sync_time
from parser import SchoolsParser

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
parser = SchoolsParser()


def round_math(avg: float) -> int:
    """Математическое округление: 7.5 -> 8, 7.4 -> 7."""
    return int(avg + 0.5)


async def sync_marks():
    """Синхронизация оценок за текущую четверть."""
    try:
        marks = parser.fetch_marks(CURRENT_QUARTER_ID)
        if marks:
            await save_marks(marks, CURRENT_QUARTER_ID)
            await set_sync_time(datetime.now().isoformat())
            logger.info(f"Синхронизация: {len(marks)} оценок")
        else:
            logger.warning("Синхронизация вернула 0 оценок (логин или структура страницы)")
    except Exception as e:
        logger.error(f"Ошибка синхронизации: {e}")


async def periodic_sync():
    """Фоновый цикл: синхронизация раз в 3 часа."""
    while True:
        await sync_marks()
        await asyncio.sleep(SYNC_INTERVAL)


@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Бот запущен.\n\n"
        "/marks — список предметов\n"
        "/quarters — все оценки за текущую четверть с расчётом"
    )


@dp.message(Command("marks"))
async def cmd_marks(message: Message):
    """Список предметов (inline-кнопки)."""
    subjects = await get_subjects(CURRENT_QUARTER_ID)
    if not subjects:
        await message.answer("Данных пока нет. Подожди синхронизации или проверь логин.")
        return

    buttons = []
    for i in range(0, len(subjects), 2):
        row = []
        for s in subjects[i:i+2]:
            row.append(InlineKeyboardButton(text=s, callback_data=f"subj:{s}"))
        buttons.append(row)

    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("Выбери предмет:", reply_markup=kb)


@dp.callback_query(F.data.startswith("subj:"))
async def cb_subject(callback: CallbackQuery):
    """По нажатию на предмет — все оценки + округлённая четвертная."""
    subject = callback.data.split(":", 1)[1]
    marks = await get_marks_by_subject(subject, CURRENT_QUARTER_ID)

    if not marks:
        await callback.message.answer(f"{subject}: оценок нет.")
        await callback.answer()
        return

    values = []
    lines = [f"📚 {subject}"]
    for m in marks:
        lines.append(f"  {m['date']}: {m['value']}")
        try:
            values.append(int(m["value"]))
        except ValueError:
            pass

    if values:
        avg = sum(values) / len(values)
        rounded = round_math(avg)
        lines.append(f"\nСреднее: {avg:.2f}")
        lines.append(f"Четвертная (округление): {rounded}")

    await callback.message.answer("\n".join(lines))
    await callback.answer()


@dp.message(Command("quarters"))
async def cmd_quarters(message: Message):
    """Все четвертные по всем предметам (округлённые)."""
    subjects = await get_subjects(CURRENT_QUARTER_ID)
    if not subjects:
        await message.answer("Данных пока нет.")
        return

    lines = ["📊 Четвертные (2 четверть):\n"]
    for subj in subjects:
        marks = await get_marks_by_subject(subj, CURRENT_QUARTER_ID)
        values = []
        for m in marks:
            try:
                values.append(int(m["value"]))
            except ValueError:
                pass
        if values:
            avg = sum(values) / len(values)
            rounded = round_math(avg)
            lines.append(f"{subj}: {rounded}  (среднее {avg:.2f}, оценок {len(values)})")

    await message.answer("\n".join(lines))


async def on_startup():
    """При старте: инициализация БД + первая синхронизация + фоновый цикл."""
    await init_db()
    await sync_marks()
    asyncio.create_task(periodic_sync())


async def main():
    dp.startup.register(on_startup)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())