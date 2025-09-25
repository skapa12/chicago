import os
import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta

# токен берем из переменных окружения (на Render нужно будет указать)
TOKEN = os.getenv("BOT_TOKEN")
GROUP_OID = 8954  # oid твоей группы (2БС42п)
GROUP_NAME = "2БС42п"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Время пар
LESSONS_TIME = {
    1: "08:15-09:50",
    2: "10:00-11:35",
    3: "12:05-13:40",
    4: "13:50-15:25",
    5: "15:35-17:10",
    6: "17:20-18:55",
    7: "19:05-20:40"
}

# Дни недели по-русски
DAYS_RU = {
    "Monday": "Понедельник",
    "Tuesday": "Вторник",
    "Wednesday": "Среда",
    "Thursday": "Четверг",
    "Friday": "Пятница",
    "Saturday": "Суббота",
    "Sunday": "Воскресенье"
}

# Кнопки
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📅 Сегодня", callback_data="today")],
    [InlineKeyboardButton(text="📅 Завтра", callback_data="tomorrow")],
])

# Получение расписания
async def fetch_schedule_for_date(date_str: str):
    url = f"https://www.ugrasu.ru/api/directory/lessons?fromdate={date_str}&todate={date_str}&groupOid={GROUP_OID}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            return await resp.json()

# Форматирование
def format_schedule(lessons, date_str: str):
    if not lessons:
        return f"📚 Группа {GROUP_NAME}\n📅 {date_str}\n\nНа этот день расписания нет."

    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
    day_name = DAYS_RU[date_obj.strftime("%A")]
    text = f"📚 Группа {GROUP_NAME}\n📅 {day_name}, {date_obj.strftime('%d.%m.%Y')}:\n\n"

    for lesson in lessons:
        subject = lesson.get("discipline") or "—"
        kind = lesson.get("kindOfWork") or "—"

        # чтобы не было дублирования времени
        time_range = LESSONS_TIME.get(lesson.get("lessonNumberStart"), "—")

        teacher = "—"
        if lesson.get("listOfLecturers"):
            teacher = lesson["listOfLecturers"][0].get("lecturer_title") \
                      or lesson["listOfLecturers"][0].get("lecturer") or "—"

        room = lesson.get("auditorium") or "—"

        text += f"📖 {subject} ({kind})\n"
        text += f"🕰 {time_range}\n"
        text += f"👤 {teacher}\n"
        text += f"🚪 {room}\n\n"
    return text

# /start
@dp.message(Command(commands=["start"]))
async def start(message: types.Message):
    await message.answer("Выберите день:", reply_markup=keyboard)

# Обработка кнопок
@dp.callback_query()
async def callback_handler(query: types.CallbackQuery):
    await query.answer()
    if query.data == "today":
        date_str = datetime.now().strftime("%Y-%m-%d")
    elif query.data == "tomorrow":
        date_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    else:
        return

    lessons = await fetch_schedule_for_date(date_str)
    await query.message.answer(format_schedule(lessons, date_str), reply_markup=keyboard)

# Дополнительно: ввод даты вручную
@dp.message()
async def custom_date(message: types.Message):
    try:
        date_obj = datetime.strptime(message.text.strip(), "%d.%m.%Y")
        date_str = date_obj.strftime("%Y-%m-%d")
        lessons = await fetch_schedule_for_date(date_str)
        await message.answer(format_schedule(lessons, date_str), reply_markup=keyboard)
    except ValueError:
        await message.answer("Введите дату в формате ДД.ММ.ГГГГ (например: 26.09.2025)")

# Запуск
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())