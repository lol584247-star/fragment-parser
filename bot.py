import asyncio
from pyrogram import Client
from pyrogram.raw.functions.payments import GetResaleStarGifts

# ================= НАСТРОЙКИ =================
API_ID = 35277224
API_HASH = "1f417dfc5bb0c94fe55989d0be8ca6bd"
BOT_TOKEN = "8906074513:AAEwuj6W7m7gSNESPFyWtIbRb6I7JG8fYs8"
TARGET_CHAT_ID = -1005846670287
SUPPORT_USERNAME = "skupmrkt"

# ID подарка (например, Plush Pepe = 5983026557784758368)
# Вы можете найти ID нужного подарка, посмотрев на него в маркете
GIFT_ID = 5983026557784758368 

# ================= КЛИЕНТЫ =================
user_app = Client("user_session", api_id=API_ID, api_hash=API_HASH)
bot_app = Client("bot_session", bot_token=BOT_TOKEN)

# ================= ПАРСЕР =================
async def monitor_market():
    print("Мониторинг TG-маркета запущен...")
    
    async with user_app:
        while True:
            try:
                result = await user_app.invoke(
                    GetResaleStarGifts(
                        gift_id=GIFT_ID,
                        sort_by_price=True,
                        stars_only=True,
                        offset="",
                        limit=10
                    )
                )
                
                for gift in result.gifts:
                    # Получаем цену в звездах
                    price = 0
                    if gift.resale_parameters:
                        price = gift.resale_parameters.star_count
                    
                    # Получаем имя владельца (юзернейм) из ответа API
                    owner_username = "Скрыт"
                    if gift.owner_name:
                        # Если имя не скрыто, показываем его
                        if gift.owner_name.startswith("@"):
                            owner_username = gift.owner_name
                        else:
                            owner_username = f"@{gift.owner_name}"
                    
                    # Форматируем сообщение
                    text = (
                        f"🎁 <b>Новый подарок в TG-маркете!</b>\n\n"
                        f"💰 <b>Цена:</b> {price} ⭐\n"
                        f"🦣 <b>Владелец:</b> {owner_username}\n"
                        f"🆔 <b>ID подарка:</b> <code>{gift.gift_id}</code>\n"
                    )
                    
                    # Отправляем в чат через бота
                    try:
                        await bot_app.send_message(TARGET_CHAT_ID, text, parse_mode="HTML")
                    except Exception as e:
                        print(f"Ошибка отправки в чат: {e}")
                        
                await asyncio.sleep(60) # Проверка раз в минуту
                
            except Exception as e:
                print(f"Ошибка при запросе: {e}")
                await asyncio.sleep(10)

# ================= ЗАПУСК =================
async def main():
    await bot_app.start()
    print("Бот запущен...")
    await monitor_market()

if __name__ == "__main__":
    asyncio.run(main())
