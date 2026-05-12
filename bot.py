
import pytz
import sqlite3
import logging
import asyncio
from datetime import datetime, timedelta
from threading import Thread

from flask import Flask, render_template, request, jsonify
from aiogram import Bot, Dispatcher, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo
)
from aiogram.client.default import DefaultBotProperties

WEBAPP_URL = "https://fitness-miniapp.onrender.com/"

TOKEN = "8733448156:AAFkVO59emlRIazwOVXGewwK0UGeEb5SAos"

ADMIN_IDS = [601663687]

logging.basicConfig(level=logging.INFO)

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

dp = Dispatcher()
router = Router()
dp.include_router(router)

app = Flask(__name__)

conn = sqlite3.connect("bookings.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_date TEXT,
    booking_time TEXT,
    comment TEXT
)
""")
conn.commit()


@router.message(Command("start"))
async def start(message: Message):

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✨ Відкрити запис",
                    web_app=WebAppInfo(
                        url=WEBAPP_URL
                    )
                )
            ]
        ]
    )

    await message.answer_photo(
        photo="https://images.unsplash.com/photo-1518611012118-696072aa579a?q=80&w=1200",
        caption=(
            "✨ <b>Онлайн запис на тренування</b>\n\n"
            "🤍 Персональні тренування\n"
            "🧘 Stretching • Wellness • Fitness\n\n"
            "Оберіть потрібну дію нижче ✨"
        ),
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@app.route("/")
def home():

    cursor.execute("""
        SELECT booking_date, booking_time, comment
        FROM bookings
        ORDER BY booking_date, booking_time
    """)

    bookings = cursor.fetchall()

    return render_template(
        "index.html",
        bookings=bookings
    )


@app.route("/api/book", methods=["POST"])
def api_book():

    data = request.json

    booking_date = data.get("date")
    booking_time = data.get("time")
    comment = data.get("comment", "-")

    cursor.execute("""
        SELECT * FROM bookings
        WHERE booking_date = ?
        AND booking_time = ?
    """, (booking_date, booking_time))

    if cursor.fetchone():
        return jsonify({
            "success": False,
            "message": "Цей час вже зайнятий"
        })

    cursor.execute("""
        INSERT INTO bookings (
            booking_date,
            booking_time,
            comment
        )
        VALUES (?, ?, ?)
    """, (
        booking_date,
        booking_time,
        comment
    ))

    conn.commit()

    for admin_id in ADMIN_IDS:
        try:
            asyncio.run(
                bot.send_message(
                    admin_id,
                    f"✨ <b>Нова бронь</b>\n\n"
                    f"📅 {booking_date}\n"
                    f"⏰ {booking_time}\n"
                    f"💬 {comment}"
                )
            )
        except:
            pass

    return jsonify({"success": True})


def run_flask():
    app.run(host="0.0.0.0", port=5000)


async def main():
    Thread(target=run_flask).start()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
