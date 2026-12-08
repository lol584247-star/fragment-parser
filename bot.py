import asyncio
from telethon import TelegramClient, functions, types

# ================= НАСТРОЙКИ =================
API_ID = 35277224
API_HASH = "1f417dfc5bb0c94fe55989d0be8ca6bd"
BOT_TOKEN = "8906074513:AAEwuj6W7m7gSNESPFyWtIbRb6I7JG8fYs8"
TARGET_CHAT_ID = -1005846670287
SUPPORT_USERNAME = "skupmrkt"

# ID подарка (например, Plush Pepe = 5983026557784758368)
GIFT_ID = 5983026557784758368 

# ================= КЛИЕНТЫ =================
# Клиент для работы от имени аккаунта (парсинг)
user_client = TelegramClient("user_session", API_ID, API_HASH)
# Клиент для отправки сообщений в чат (бот)
from aiogram import Bot
bot = Bot(token=BOT_TOKEN)

# ================= ПАРСЕР =================
async def monitor_market():
    print("Мониторинг TG-маркета запущен...")
    
    async with user_client:
        while True:
            try:
                # Запрашиваем подарки на перепродаже
                result = await user_client(functions.payments.GetResaleStarGiftsRequest(
                    gift_id=GIFT_ID,
                    offset="",
                    limit=10,
                    sort_by_price=True,
                    stars_only=True,
                    attributes_hash=0  # Обязательный параметр для первого запроса
                ))
                
                for gift in result.gifts:
                    # Получаем цену в звездах
                    price = 0
                    if hasattr(gift, 'resale_parameters') and gift.resale_parameters:
                        price = gift.resale_parameters.star_count
                    
                    # Получаем имя владельца
                    owner_username = "Скрыт"
                    if hasattr(gift, 'owner_name') and gift.owner_name:
                        if gift.owner_name.startswith("@"):
                            owner_username = gift.owner_name
                        else:
                            owner_username = f"@{gift.owner_name}"
                    
                    text = (
                        f"🎁 <b>Новый подарок в TG-маркете!</b>\n\n"
                        f"💰 <b>Цена:</b> {price} ⭐\n"
                        f"🦣 <b>Владелец:</b> {owner_username}\n"
                    )
                    
                    try:
                        await bot.send_message(TARGET_CHAT_ID, text, parse_mode="HTML")
                    except Exception as e:
                        print(f"Ошибка отправки в чат: {e}")
                        
                await asyncio.sleep(60)
                
            except Exception as e:
                print(f"Ошибка при запросе: {e}")
                await asyncio.sleep(10)

# ================= ЗАПУСК =================
async def main():
    await user_client.start()
    print("Бот запущен...")
    await monitor_market()

if __name__ == "__main__":
    asyncio.run(main())
