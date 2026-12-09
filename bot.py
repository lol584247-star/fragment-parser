import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from TelegramGifts import TelegramGifts

load_dotenv()

PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")
SELLER_BOT_TOKEN = os.getenv("SELLER_BOT_TOKEN", "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0")
DEALS_CHANNEL_ID = int(os.getenv("DEALS_CHANNEL_ID", "-1005905704466"))

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
seller_dp = Dispatcher()

deals_db = {}
seen = set()

async def parse_loop():
    gifts = TelegramGifts()
    while True:
        try:
            # Получаем все подарки (или можно конкретную коллекцию)
            all_gifts = gifts.get_regular_gifts()
            for g in all_gifts[:5]: # берем первые 5 для теста
                if g.full_name in seen: continue
                seen.add(g.full_name)
                
                # Данные, которые дает библиотека:
                # g.full_name, g.floor_price (цена), но НЕТ юзернейма продавца
                deal = {
                    "id": g.full_name,
                    "search": "#?",
                    "gift_name": g.full_name,
                    "price": str(g.floor_price) if g.floor_price else "0",
                    "market": "TG-маркет",
                    "contact": "@unknown", # Тут будет заглушка
                    "nft_link": "https://t.me/nft_link"
                }
                await publish_deal(deal)
        except Exception as e:
            print(f"Ошибка: {e}")
        await asyncio.sleep(30)

async def publish_deal(deal):
    if deal["id"] in deals_db: return
    deals_db[deal["id"]] = deal
    text = (
        f"📦 <b>Поиск: {deal['search']}</b>\n\n"
        f"Название: {deal['gift_name']}\n\n"
        f"⭐ Цена: {deal['price']} TON ⭐\n"
        f"🌀 Маркет: {deal['market']}\n"
        f"🦣 Мохнатый: <tg-spoiler>@{'*' * 10}</tg-spoiler>"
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
    except Exception: pass
    text_ls = (
        f"🎁 <b>Новый подарок!</b>\n\n"
        f"📦 Поиск: {deal['search']}\n\n"
        f"Название: {deal['gift_name']}\n"
        f"⭐ Цена: {deal['price']} TON ⭐\n"
        f"🌀 Маркет: {deal['market']}\n"
        f"🦣 Мохнатый: {deal['contact']}"
    )
    kb_ls = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎨 Открыть NFT", url="https://t.me/nft_link")]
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
    print("Запуск теста TelegramGifts...")
    await asyncio.gather(parse_loop(), seller_dp.start_polling(seller_bot))

if __name__ == "__main__":
    asyncio.run(main())
