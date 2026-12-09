import asyncio
import os
import re
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.types import User

load_dotenv()

# ================= НАСТРОЙКИ =================
PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")
SELLER_BOT_TOKEN = os.getenv("SELLER_BOT_TOKEN", "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0")
DEALS_CHANNEL_ID = int(os.getenv("DEALS_CHANNEL_ID", "-1005905704466"))

API_ID = int(os.getenv("TELEGRAM_API_ID", "0"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "")
TELEGRAM_SESSION = os.getenv("TELEGRAM_SESSION", "")
SOURCE_CHANNEL = os.getenv("SOURCE_CHANNEL", "")

if not PARSER_BOT_TOKEN or not TELEGRAM_SESSION or not SOURCE_CHANNEL:
    raise ValueError("Проверь переменные!")

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
seller_dp = Dispatcher()

deals_db = {}
client = TelegramClient(StringSession(TELEGRAM_SESSION), API_ID, API_HASH)

@client.on(events.NewMessage(chats=SOURCE_CHANNEL))
async def handle_new_message(event):
    # 1. Отсекаем ботов и каналы (берем только людей)
    sender = await event.get_sender()
    if not isinstance(sender, User) or sender.bot:
        return

    text = event.message.text
    if not text or ("Поиск:" not in text and "Название:" not in text):
        return

    deal_id = f"deal_{event.message.id}"
    
    # 2. Ищем название (до переноса строки)
    name_match = re.search(r"Название:\s*([^\n]+)", text)
    gift_name = name_match.group(1).strip() if name_match else "Неизвестно"

    # 3. Ищем цену (только цифры)
    price_match = re.search(r"Цена:\s*(\d+)", text)
    price = price_match.group(1).strip() if price_match else "0"

    # 4. Ищем ссылку на NFT (http или t.me)
    nft_link = "https://t.me/nft_link"
    link_match = re.search(r"(https?://\S+|t\.me/\S+)", text)
    if link_match:
        nft_link = link_match.group(1).strip()

    # 5. Ищем юзернейм (мамонта) - берем только из текста, игнорируя шапку
    contact = "@unknown"
    contact_match = re.search(r"@([a-zA-Z0-9_]{4,32})", text)
    if contact_match:
        contact = f"@{contact_match.group(1)}"

    deal = {
        "id": deal_id,
        "gift_name": gift_name,
        "search": "#?",
        "price": price,
        "market": "TG-маркет",
        "contact": contact, 
        "nft_link": nft_link
    }
    
    await publish_deal(deal)

async def publish_deal(deal):
    if deal["id"] in deals_db: return
    deals_db[deal["id"]] = deal

    text = (
        f"📦 <b>Поиск: {deal['search']}</b>\n\n"
        f"Название: {deal['gift_name']}\n\n"
        f"⭐ Цена: {deal['price']} ⭐\n"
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
        f"⭐ Цена: {deal['price']} ⭐\n"
        f"🌀 Маркет: {deal['market']}\n"
        f"🦣 Мохнатый: {deal['contact']}\n\n"
        f"🔗 <b>Ссылка на NFT:</b>\n{deal['nft_link']}"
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
    print("Запуск...")
    await client.connect()
    if not await client.is_user_authorized():
        print("ОШИБКА: Сессия недействительна.")
        return
        
    print("Telethon слушает канал.")
    await seller_dp.start_polling(seller_bot)

if __name__ == "__main__":
    asyncio.run(main())
