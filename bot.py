import asyncio
import aiohttp
import os
import json
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

# ================= НАСТРОЙКИ =================
BOT_TOKEN = "9019252112:AAFOJtqYhU0IeV-cbsxUc6ysDndg1pFJQUQ"
TARGET_CHAT_ID = "-1005859310235" 

# Куки, которые вы достали
COOKIES = {
    "stel_ssid": "1cbed1b77c89184c7b_9366196061713226465",
    "stel_token": "463bd17b99514db62d2e556eea7b0e6f463bd162463bd32e90f58de0c0ad5ee4593fb",
    "stel_ton_token": "Ujjj3a4wEzKQfXXaln8_FYMQ-cgoL0aafshx-9TbDn6DzfeBHwhJ2D-5tg1e-s_jCzbgxiozmDePHmn9w3zyT1e5JN2zlmY"
}

# Хранилище уже увиденных лотов
seen_lots = set()

# ================= БОТ =================
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ================= ЛОГИКА ПАРСЕРА =================
async def fetch_fragment_gifts():
    """Запрашивает список новых подарков с Fragment"""
    # ЭТО ПРИМЕР. В реальности URL и параметры могут отличаться!
    url = "https://fragment.com/api/gifts" 
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://fragment.com/",
        "X-Requested-With": "XMLHttpRequest"
    }
    
    async with aiohttp.ClientSession(cookies=COOKIES, headers=headers) as session:
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    print(f"Ошибка доступа к Fragment: {response.status}")
                    return None
        except Exception as e:
            print(f"Ошибка сети: {e}")
            return None

def format_notification(gift):
    """Форматирует заявку по вашему шаблону"""
    name = gift.get("name", "Неизвестно")
    model = gift.get("model", "Неизвестно")
    symbol = gift.get("symbol", "")
    number = gift.get("number", "")
    price = gift.get("price", 0)
    owner = gift.get("owner", "Неизвестен")
    
    text = (
        f"🎁 <b>Новый подарок</b>\n\n"
        f"<b>Название:</b> {name}\n"
        f"<b>Модель:</b> {model}\n"
        f"<b>Символ:</b> {symbol}\n"
        f"<b>Номер:</b> {number}\n\n"
        f"⭐ <b>Цена:</b> {price} звёзд\n"
        f"🌀 <b>Маркет:</b> Fragment\n"
        f"🦣 <b>Владелец:</b> @{owner}"
    )
    return text

async def send_notification(gift):
    text = format_notification(gift)
    
    # Кнопки "Занято" и "Отписал"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="ЗАНЯТО", callback_data="btn_busy")],
        [InlineKeyboardButton(text="ОТПИСАЛ", callback_data="btn_wrote")]
    ])
    
    try:
        await bot.send_message(chat_id=TARGET_CHAT_ID, text=text, reply_markup=kb, parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка отправки: {e}")

async def monitor_fragment():
    """Бесконечный цикл проверки новых лотов"""
    print("Мониторинг Fragment запущен...")
    
    while True:
        data = await fetch_fragment_gifts()
        
        if data and isinstance(data, list):
            for gift in data:
                # Создаем уникальный ID для подарка, чтобы не спамить
                gift_id = f"{gift.get('symbol')}_{gift.get('number')}"
                
                if gift_id not in seen_lots:
                    seen_lots.add(gift_id)
                    
                    # Фильтр по цене (пример: от 1000 до 10000)
                    price = gift.get("price", 0)
                    if 1000 <= price <= 10000:
                        await send_notification(gift)
                        
        # Задержка, чтобы не забанили (30 секунд)
        await asyncio.sleep(30)

# ================= ОБРАБОТКА КНОПОК =================
@dp.callback_query(F.data == "btn_wrote")
async def handle_wrote(call: CallbackQuery):
    await call.answer("Вы нажали 'Отписал'. Информация передана.", show_alert=True)
    # Можно добавить логику: удалить сообщение или поменять кнопки

@dp.callback_query(F.data == "btn_busy")
async def handle_busy(call: CallbackQuery):
    await call.answer("Вы нажали 'Занято'.", show_alert=True)

# ================= ЗАПУСК =================
async def main():
    # Запускаем мониторинг в фоне
    asyncio.create_task(monitor_fragment())
    # Держим бота живым
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
