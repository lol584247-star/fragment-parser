import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from fragment_api_py import FragmentClient
from fragment_api_py.types import SearchGiftsFilter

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
async def monitor_fragment():
    """Бесконечный цикл проверки новых лотов через библиотеку"""
    print("Мониторинг Fragment запущен...")
    
    # Создаем клиент с вашими куками
    # Внимание: для работы библиотеки может потребоваться seed-фраза кошелька,
    # но для простого поиска подарков иногда достаточно только куки.
    # Если библиотека потребует seed, код нужно будет дополнить.
    async with FragmentClient(cookies=COOKIES) as client:
        while True:
            try:
                # Ищем подарки в нужном ценовом диапазоне (от 1000 до 10000 звезд)
                # Точный синтаксис фильтра может отличаться, смотрите документацию библиотеки
                gifts = await client.search_gifts(
                    filter=SearchGiftsFilter(
                        min_price=1000,
                        max_price=10000
                    )
                )
                
                for gift in gifts:
                    # Создаем уникальный ID для подарка
                    gift_id = f"{gift.symbol}_{gift.number}"
                    
                    if gift_id not in seen_lots:
                        seen_lots.add(gift_id)
                        await send_notification(gift)
                        
            except Exception as e:
                print(f"Ошибка при поиске: {e}")
                
            # Задержка, чтобы не забанили (30 секунд)
            await asyncio.sleep(30)

def format_notification(gift):
    """Форматирует заявку по вашему шаблону"""
    text = (
        f"🎁 <b>Новый подарок</b>\n\n"
        f"<b>Название:</b> {gift.name}\n"
        f"<b>Модель:</b> {gift.model}\n"
        f"<b>Символ:</b> {gift.symbol}\n"
        f"<b>Номер:</b> {gift.number}\n\n"
        f"⭐ <b>Цена:</b> {gift.price} звёзд\n"
        f"🌀 <b>Маркет:</b> Fragment\n"
        f"🦣 <b>Владелец:</b> @{gift.owner}"
    )
    return text

async def send_notification(gift):
    text = format_notification(gift)
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="ЗАНЯТО", callback_data="btn_busy")],
        [InlineKeyboardButton(text="ОТПИСАЛ", callback_data="btn_wrote")]
    ])
    
    try:
        await bot.send_message(chat_id=TARGET_CHAT_ID, text=text, reply_markup=kb, parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка отправки: {e}")

# ================= ОБРАБОТКА КНОПОК =================
@dp.callback_query(F.data == "btn_wrote")
async def handle_wrote(call: CallbackQuery):
    await call.answer("Вы нажали 'Отписал'. Информация передана.", show_alert=True)

@dp.callback_query(F.data == "btn_busy")
async def handle_busy(call: CallbackQuery):
    await call.answer("Вы нажали 'Занято'.", show_alert=True)

# ================= ЗАПУСК =================
async def main():
    asyncio.create_task(monitor_fragment())
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
