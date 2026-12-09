import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from amrkt import MarketClient

load_dotenv()

# ================= НАСТРОЙКИ =================
PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")
SELLER_BOT_TOKEN = os.getenv("SELLER_BOT_TOKEN", "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0")
DEALS_CHANNEL_ID = int(os.getenv("DEALS_CHANNEL_ID", "-1005905704466"))

API_ID = int(os.getenv("TELEGRAM_API_ID", "0"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "")
SESSION = os.getenv("TELEGRAM_SESSION", "") # Пока используем как имя файла или строку

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
seller_dp = Dispatcher()

deals_db = {}
seen_ids = set()

async def parse_market():
    # Подключаемся к API маркета
    # amrkt использует Pyrogram сессии, поэтому передаем api_id, api_hash и имя сессии.
    # Если у тебя сессия в виде строки, возможно, придется адаптировать под документацию amrkt.
    async with MarketClient(api_id=API_ID, api_hash=API_HASH, session_name="parser_session") as client:
        try:
            # Ищем подарки. В fetch_feed или search_gifts можно получить последние лоты.
            feed = await client.get_feed()
            
            for item in feed.items:
                if item.type == "listing" and item.gift.id not in seen_ids:
                    seen_ids.add(item.gift.id)
                    
                    gift = item.gift
                    # Данные из API: gift.title, gift.sale_price_ton, gift.seller.username, gift.link
                    
                    deal = {
                        "id": str(gift.id),
                        "search": f"#{gift.id}", # ID лота
                        "gift_name": gift.title,
                        "price": str(int(gift.sale_price_ton)), # Цена в TON
                        "market": "TG-маркет",
                        "contact": f"@{gift.seller.username}" if gift.seller else "@unknown",
                        "nft_link": gift.link # Прямая ссылка на NFT
                    }
                    
                    await publish_deal(deal)
        except Exception as e:
            print(f"Ошибка API: {e}")

async def publish_deal(deal):
    if deal["id"] in deals_db: return
    deals_db[deal["id"]] = deal

    text = (
        f"📦 <b>Поиск: {deal['search']}</b>\n\n"
        f"Название: {deal['gift_name']}\n\n"
        f"⭐ Цена: {deal['price']} TON ⭐\n"
        f"🌀 Маркет: {deal['market']}\n"
        f"🦣 Мохнатый: <tg-spoiler>@{'*' * 10}</tg-spoiler>\n"
        f"🔗 NFT: <tg-spoiler>https://t.me/*******</tg-spoiler>"
    )
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ ОТПИСАЛ", callback_data=f"accept_{deal['id']}")]
    ])
    
    try:
        await seller_bot.send_message(chat_id=DEALS_CHANNEL_ID, text=text, reply_markup=kb, parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка публикации: {e}")

@seller_dp.callback_query(F.data.startswith("accept_"))
async def accept_gift(call: CallbackQuery):
    user_id = call.from_user.id
    deal_id = call.data.split("_", 1)[1] 
    deal = deals_db.get(deal_id)

    if not deal or deal.get("taken"):
        await call.answer("❌ Подарок уже занят!", show_alert=True)
        return

    deal["taken"] = True
    try:
        red_kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ ЗАНЯТО", callback_data="already_taken")]])
        await call.message.edit_reply_markup(reply_markup=red_kb)
    except Exception:
        pass

    text_ls = (
        f"🎁 <b>Новый подарок!</b>\n\n"
        f"📦 Поиск: {deal['search']}\n\n"
        f"Название: {deal['gift_name']}\n"
        f"⭐ Цена: {deal['price']} TON ⭐\n"
        f"🌀 Маркет: {deal['market']}\n"
        f"🦣 Мохнатый: {deal['contact']}"
    )
    
    clean_username = deal['contact'].replace('@', '')
    kb_ls = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🦣 Открыть мамонта", url=f"https://t.me/{clean_username}")],
        [InlineKeyboardButton(text="🎨 Открыть NFT", url=deal["nft_link"])]
    ])

    try:
        await call.bot.send_message(chat_id=user_id, text=text_ls, reply_markup=kb_ls, parse_mode="HTML")
        await call.answer("✅ Успешно!")
    except Exception:
        await call.answer("⚠️ Нажмите /start у бота-продавца!", show_alert=True)

@seller_dp.callback_query(F.data == "already_taken")
async def already_taken(call: CallbackQuery):
    await call.answer("❌ Подарок уже занят!", show_alert=True)

async def main():
    print("Запуск API-парсера...")
    async def loop():
        while True:
            await parse_market()
            await asyncio.sleep(5)
            
    await asyncio.gather(
        loop(),
        seller_dp.start_polling(seller_bot)
    )

if __name__ == "__main__":
    asyncio.run(main())
