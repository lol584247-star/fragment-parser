import asyncio
from telethon import TelegramClient, functions
from telethon.sessions import StringSession
from aiogram import Bot

API_ID = 35277224
API_HASH = "1f417dfc5bb0c94fe55989d0be8ca6bd"
BOT_TOKEN = "8906074513:AAEwuj6W7m7gSNESPFyWtIbRb6I7JG8fYs8"
TARGET_CHAT_ID = -1005846670287
GIFT_ID = 5983026557784758368 

# Просто инициализируем клиент БЕЗ строки сессии
user_client = TelegramClient("user_session", API_ID, API_HASH)
bot = Bot(token=BOT_TOKEN)

async def main():
    # При запуске он создаст файл сессии и будет работать
    await user_client.start()
    print("Бот запущен и авторизован!")
    
    async with user_client:
        while True:
            try:
                result = await user_client(functions.payments.GetResaleStarGiftsRequest(
                    gift_id=GIFT_ID, offset="", limit=10,
                    sort_by_price=True, stars_only=True, attributes_hash=0
                ))
                for gift in result.gifts:
                    price = gift.resale_parameters.star_count if gift.resale_parameters else 0
                    owner = gift.owner_name if gift.owner_name else "Скрыт"
                    text = f"🎁 Подарок!\n💰 Цена: {price} ⭐\n🦣 Владелец: {owner}"
                    await bot.send_message(TARGET_CHAT_ID, text, parse_mode="HTML")
                await asyncio.sleep(60)
            except Exception as e:
                print(f"Ошибка: {e}")
                await asyncio.sleep(10)

if __name__ == "__main__":
    asyncio.run(main())
