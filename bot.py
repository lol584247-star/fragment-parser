import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

# ================= НАСТРОЙКИ =================
BOT_TOKEN = "9019252112:AAFOJtqYhU0IeV-cbsxUc6ysDndg1pFJQUQ"
TARGET_CHAT_ID = "-1005859310235"

COOKIES = {
    "stel_ssid": "1cbed1b77c89184c7b_9366196061713226465",
    "stel_token": "463bd17b99514db62d2e556eea7b0e6f463bd162463bd32e90f58de0c0ad5ee4593fb",
    "stel_ton_token": "Ujjj3a4wEzKQfXXaln8_FYMQ-cgoL0aafshx-9TbDn6DzfeBHwhJ2D-5tg1e-s_jCzbgxiozmDePHmn9w3zyT1e5JN2zlmY"
}

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
seen_lots = set()

# ================= ПАРСЕР БЕЗ БИБЛИОТЕК =================
async def monitor_fragment():
    print("Мониторинг запущен (через aiohttp)...")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://fragment.com/",
        "X-Requested-With": "XMLHttpRequest"
    }
    
    # ЭТОТ URL МОЖЕТ НЕ РАБОТАТЬ. ЕСЛИ БОТ МОЛЧИТ - НУЖНО СМОТРЕТЬ СЕТЬ В БРАУЗЕРЕ.
    url = "https://fragment.com/api/gifts/onsale" 
    
    async with aiohttp.ClientSession(cookies=COOKIES, headers=headers) as session:
        while True:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        # Если пришли данные, пробуем их разобрать
                        if data and isinstance(data, dict) and "gifts" in data:
                            for gift in data["gifts"]:
                                gift_id = f"{gift.get('symbol')}_{gift.get('number')}"
                                if gift_id not in seen_lots:
                                    seen_lots.add(gift_id)
                                    await send_notification(gift)
                    else:
                        print(f"Ошибка сервера Fragment: {response.status}")
            except Exception as e:
                print(f"Ошибка сети: {e}")
            
            # Проверка раз в 30 секунд
            await asyncio.sleep(30)

async def send_notification(gift):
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
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="ЗАНЯТО", callback_data="btn_busy")],
        [InlineKeyboardButton(text="ОТПИСАЛ", callback_data="btn_wrote")]
    ])
    
    try:
        await bot.send_message(chat_id=TARGET_CHAT_ID, text=text, reply_markup=kb, parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка отправки: {e}")

# ================= КНОПКИ =================
@dp.callback_query(F.data == "btn_wrote")
async def handle_wrote(call: CallbackQuery):
    await call.answer("Отписал", show_alert=True)

@dp.callback_query(F.data == "btn_busy")
async def handle_busy(call: CallbackQuery):
    await call.answer("Занято", show_alert=True)

# ================= ЗАПУСК =================
async def main():
    asyncio.create_task(monitor_fragment())
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
