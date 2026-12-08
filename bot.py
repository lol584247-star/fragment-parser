import asyncio
from telethon import TelegramClient, functions
from telethon.sessions import StringSession
from aiogram import Bot

# ================= НАСТРОЙКИ =================
API_ID = 35277224
API_HASH = "1f417dfc5bb0c94fe55989d0be8ca6bd"

BOT_TOKEN = "8906074513:AAEwuj6W7m7gSNESPFyWtIbRb6I7JG8fYs8"
TARGET_CHAT_ID = -1005846670287

# Вставлена ваша строка сессии
SESSION_STRING = "1AZWarzYBu1wI-oaV1bt_LL094DOC85DGEuVyXRqhzIwqh4TuSR0i1FPwJF3PmhHgfyHc15_-w8AGYuanlqYu8FaQI-_t23NAG6WCNbGgTo0kLGCNUF63Rtcp-eZz5ZisKfmAaf9EH7ZRvwBULv-mL9Z1-Co-mHmNxPnGy0ZugomVGFEUZR1UdczRrwcELqq_rDbYvPwEa-ISZ1i0T0M_yN9Xnjgd0nAw4T904iRPOn9Z93cRXprG9S1I5yjwViK2mBckKKUk1A35Wk5geud3VgQ76R5RCIz2pqwQVxpXPCD-Y1G3561tqSlqtqn7F080VvcbuBz1XMa-JWrm-t9mRk57-FtPmE="

GIFT_ID = 5983026557784758368 

# ================= КЛИЕНТЫ =================
user_client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
bot = Bot(token=BOT_TOKEN)

# ================= ПАРСЕР =================
async def monitor_market():
    print("Мониторинг TG-маркета запущен...")
    
    async with user_client:
        while True:
            try:
                result = await user_client(functions.payments.GetResaleStarGiftsRequest(
                    gift_id=GIFT_ID,
                    offset="",
                    limit=10,
                    sort_by_price=True,
                    stars_only=True,
                    attributes_hash=0
                ))
                
                for gift in result.gifts:
                    price = 0
                    if hasattr(gift, 'resale_parameters') and gift.resale_parameters:
                        price = gift.resale_parameters.star_count
                    
                    owner_username = "Скрыт"
                    if hasattr(gift, 'owner_name') and gift.owner_name:
                        owner_username = gift.owner_name if gift.owner_name.startswith("@") else f"@{gift.owner_name}"
                    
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
    await user_client.connect()
    print("Бот запущен...")
    await monitor_market()

if __name__ == "__main__":
    asyncio.run(main())
