import asyncio
import os
import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
import re

load_dotenv()

# ================= НАСТРОЙКИ =================
PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")
SELLER_BOT_TOKEN = os.getenv("SELLER_BOT_TOKEN", "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0")
DEALS_CHANNEL_ID = int(os.getenv("DEALS_CHANNEL_ID", "-1005905704466"))

SOURCE_URL = os.getenv("SOURCE_URL", "https://t.me/s/parsersweetynft")
if "/s/" not in SOURCE_URL and "t.me/" in SOURCE_URL:
    SOURCE_URL = SOURCE_URL.replace("t.me/", "t.me/s/")

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
seller_dp = Dispatcher()

deals_db = {}
last_message_id = 0

# ================= ПАРСИНГ =================
async def parse_web_channel():
    global last_message_id
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(SOURCE_URL, timeout=15)
            soup = BeautifulSoup(response.text, "html.parser")
            
            messages = soup.find_all("div", class_="tgme_widget_message")
            
            for msg in reversed(messages):
                msg_id_str = msg.get("data-post")
                if not msg_id_str: continue
                try: msg_id = int(msg_id_str.split("/")[-1])
                except ValueError: continue

                if msg_id <= last_message_id: continue
                last_message_id = msg_id
                
                text_div = msg.find("div", class_="tgme_widget_message_text")
                if not text_div: continue
                text = text_div.get_text(separator="\n")
                
                if "Поиск:" not in text and "Название:" not in text: continue
                
                # --- ПАРСИНГ ДАННЫХ ИЗ ТЕКСТА ---
                search_num = "#?"
                gift_name = "Неизвестно"
                price = "0"
                contact = "@unknown"
                nft_link = "" # В веб-версии ссылка на NFT скрыта за кнопкой, мы сделаем заглушку
                
                # 1. Номер поиска
                search_match = re.search(r"Поиск:\s*(#\d+)", text)
                if search_match: search_num = search_match.group(1).strip()
                
                # 2. Название
                name_match = re.search(r"Название:\s*([^\n]+)", text)
                if name_match: gift_name = name_match.group(1).strip()
                
                # 3. Цена
                price_match = re.search(r"Цена:\s*(\d+)", text)
                if price_match: price = price_match.group(1).strip()
                
                # 4. Юзер (Мохнатый)
                contact_match = re.search(r"Мохнатый:\s*@([a-zA-Z0-9_]{4,32})", text)
                if contact_match: 
                    contact = f"@{contact_match.group(1)}"
                else:
                    # Если нет слова "Мохнатый", ищем просто @
                    contact_match = re.search(r"@([a-zA-Z0-9_]{4,32})", text)
                    if contact_match: contact = f"@{contact_match.group(1)}"

                # 5. Ссылка на NFT (в маркете она часто скрыта за кнопкой, 
                # поэтому мы генерируем ссылку на профиль маркета или ставим заглушку)
                # Если в тексте есть http - берем его
                link_match = re.search(r"(https?://\S+)", text)
                if link_match: 
                    nft_link = link_match.group(1).strip()

                await publish_deal({
                    "id": f"deal_{msg_id}",
                    "search": search_num,
                    "gift_name": gift_name,
                    "price": price,
                    "market": "TG-маркет",
                    "contact": contact,
                    "nft_link": nft_link
                })
                
    except Exception as e:
        print(f"Ошибка парсинга: {e}")

async def publish_deal(deal):
    if deal["id"] in deals_db: return
    deals_db[deal["id"]] = deal

    # В КАНАЛ: скрываем всё, кроме поиска и названия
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

# ================= ОБРАБОТКА КНОПОК =================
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

    # В ЛС: всё раскрыто
    text_ls = (
        f"🎁 <b>Новый подарок!</b>\n\n"
        f"📦 Поиск: {deal['search']}\n\n"
        f"Название: {deal['gift_name']}\n"
        f"⭐ Цена: {deal['price']} ⭐\n"
        f"🌀 Маркет: {deal['market']}\n"
        f"🦣 Мохнатый: {deal['contact']}"
    )
    
    clean_username = deal['contact'].replace('@', '')
    
    # Формируем кнопки. Если ссылки на NFT нет, ведем на профиль маркета (или мамонта)
    nft_url = deal['nft_link'] if deal['nft_link'] else "https://t.me/TGmarket"
    
    kb_ls = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🦣 Открыть мамонта", url=f"https://t.me/{clean_username}")],
        [InlineKeyboardButton(text="🎨 Открыть NFT", url=nft_url)]
    ])

    try:
        await call.bot.send_message(chat_id=user_id, text=text_ls, reply_markup=kb_ls, parse_mode="HTML")
        await call.answer("✅ Успешно!")
    except Exception:
        await call.answer("⚠️ Нажмите /start у бота-продавца!", show_alert=True)

@seller_dp.callback_query(F.data == "already_taken")
async def already_taken(call: CallbackQuery):
    await call.answer("❌ Подарок уже занят!", show_alert=True)

async def parse_loop():
    while True:
        await parse_web_channel()
        await asyncio.sleep(10)

async def main():
    print("Запуск парсера...")
    await asyncio.gather(
        parse_loop(),
        seller_dp.start_polling(seller_bot)
    )

if __name__ == "__main__":
    asyncio.run(main())
