
import aiosqlite
import asyncio
import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.types import ReplyKeyboardRemove, ReplyKeyboardMarkup, KeyboardButton

BOT_TOKEN = '8204549497:AAFL1DlYVnqpQqHsWcxvcTgQWqzN1y51ec4'


butt_start = KeyboardButton(text='На работу!')
butt_stop = KeyboardButton(text='В пизду, домой хочу')
butt_time = KeyboardButton(text='Сколько я батрачил')

# объект Reply-клавиатура
keyboard = ReplyKeyboardMarkup(resize_keyboard=True, keyboard=[[butt_start, butt_stop, butt_time]]) 


bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# Создание базы данных
DB_PATH = 'work_times.db'
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS work_time (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT,
            start_time TEXT,
            stop_time TEXT
        )
        """)
        await db.commit()


@dp.message(Command(commands=['start']))
async def cmd_start(message: types.Message):

    print(f"Start command received from {message.from_user.id}")

    await message.reply("Бот активен в группе!", reply_markup=keyboard)



# обработка сообщения о начале смены
@dp.message(lambda message: message.text == 'На работу!')
async def process_start_command(message: types.Message):

    print(f"Start work command from user {message.from_user.id} in chat {message.chat.id} ({message.chat.type})")

    user_id = message.from_user.id
    now = datetime.datetime.now()
    date_str = now.date().isoformat()
    start_time = now.isoformat()

    async with aiosqlite.connect(DB_PATH) as db:
        # Проверяем, есть ли уже открытая смена у пользователя на сегодня
        cursor = await db.execute("SELECT id FROM work_time WHERE user_id = ? AND date = ? AND stop_time IS NULL", (user_id, date_str))
        existing_shift = await cursor.fetchone()

        if existing_shift:
            await message.reply("На вторую смену хочешь? Сначала первую закончи.", reply_markup=keyboard)
            return

        # Создаем новую запись с началом смены, без времени окончания
        await db.execute("""
            INSERT INTO work_time(user_id, date, start_time, stop_time)
            VALUES (?, ?, ?, NULL)
        """, (user_id, date_str, start_time))
        await db.commit()

    await message.reply("Ой, братишка, вернулся, да?", reply_markup=keyboard)



# обработка сообщения об окончании смены
@dp.message(lambda message: message.text == 'В пизду, домой хочу' ) 
async def process_stop_command(message: types.Message):

    print(f"Stop work command from user {message.from_user.id}")

    user_id = message.from_user.id
    now = datetime.datetime.now()
    stop_time = now.isoformat()
    date_str = now.date().isoformat()

    async with aiosqlite.connect(DB_PATH) as db:
    # Находим последнюю незавершенную смену за сегодня и обновляем время окончания
        cursor = await db.execute("""
            SELECT id FROM work_time 
            WHERE user_id = ? AND date = ? AND stop_time IS NULL
            ORDER BY start_time DESC LIMIT 1
        """, (user_id, date_str))
        row = await cursor.fetchone()

        if row is None:
            await message.reply("Ты ещё не начал смену на благо Зелёного слона сегодня!", reply_markup=keyboard)
            return

        shift_id = row[0]
        await db.execute("""
            UPDATE work_time SET stop_time = ? WHERE id = ?
        """, (stop_time, shift_id))
        await db.commit()

    await message.reply("Смена не кончится никогда!", reply_markup=keyboard)



# обработка сообщения с временем работы
@dp.message(lambda message: message.text == 'Сколько я батрачил') 
async def process_time_command(message: types.Message):

    print(f"Work time request from user {message.from_user.id}")

    user_id = message.from_user.id
    date_str = datetime.datetime.now().date().isoformat()
    
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            SELECT start_time, stop_time FROM work_time
            WHERE user_id = ? AND date = ? AND stop_time IS NOT NULL
        """, (user_id, date_str))
        rows = await cursor.fetchall()

    if not rows:
        await message.reply("Ты сегодня не работал на благо Зелёного слона!", reply_markup=keyboard)
        return
        
    total_seconds = 0
    for start_iso, stop_iso in rows:
        start = datetime.datetime.fromisoformat(start_iso)
        stop = datetime.datetime.fromisoformat(stop_iso)
        total_seconds += (stop - start).total_seconds()

    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    
    await message.reply(f"Сегодня ты отработал {hours} ч. {minutes} мин.", reply_markup=keyboard)



async def main():
    await init_db()
    print("Starting polling...")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
