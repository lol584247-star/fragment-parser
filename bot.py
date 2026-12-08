import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart

load_dotenv()

# ================= НАСТРОЙКИ =================
PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")
SELLER_BOT_TOKEN = os.getenv("SELLER_BOT_TOKEN", "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0")

if not PARSER_BOT_TOKEN:
    raise ValueError("Добавь PARSER_BOT_TOKEN в переменные!")

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
dp = Dispatcher()

# Временное хранилище (в идеале БД)
deals_db = {}

# ================= ПРОВЕРКА БОТА-ПРОДАВЦА =================
async def is_bot_started(user_id: int) -> bool:
    try:
        await seller_bot.send_chat_action(chat_id=user_id, action="typing")
        return True
    except Exception:
        return False

# ================= ЗАГЛУШКА ПАРСИНГА (замени на реальный парсинг) =================
async def get_real_deals():
    return [
        {
            "id": "deal_101", 
            "type": "NFT", 
            "title": "Срочно куплю NFT из коллекции X", 
            "price": "100", 
            "currency": "TON", 
            "desc": "Нужен конкретный токен. Оплата моментальная.", 
            "contact": "@nft_buyer", 
            "link": "https://t.me/nft_market/1"
        },
        {
            "id": "deal_102", 
            "type": "⭐ Звезды", 
            "title": "Продам 5000 Stars", 
            "price": "90", 
            "currency": "USD", 
            "desc": "Продаю звезды дешево, быстро. Без кидал.", 
            "contact": "@stars_seller", 
            "link": "https://t.me/stars_market/2"
        },
        {
            "id": "deal_103", 
            "type": "👤 Юзы", 
            "title": "Куплю отлежавшиеся юзы", 
            "price": "Договорная", 
            "currency": "", 
            "desc": "Нужны аккаунты с отлежкой от 6 месяцев.", 
            "contact": "@uz_buyer", 
            "link": "https://t.me/uz_market/3"
        },
    ]

# ================= КЛАВИАТУРЫ =================
def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Получить новые заявки", callback_data="get_deals")],
        [InlineKeyboardButton(text="📞 Поддержка", url="https://t.me/твой_саппорт")]
    ])

# ================= СТАРТ =================
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "👋 Привет! Это парсер-маркет.\n"
        "Нажми «Получить новые заявки», чтобы увидеть лоты.",
        reply_markup=main_menu_kb()
    )

# ================= ВЫДАЧА ЗАЯВОК В БОТЕ =================
@dp.callback_query(F.data == "get_deals")
async def show_deals(call: CallbackQuery):
    deals = await get_real_deals()
    
    if not deals:
        await call.message.answer("Новых заявок пока нет.")
        return

    for d in deals:
        deals_db[d["id"]] = d
        
        # Тот самый формат изначально (как на скриншоте)
        deal_text = (
            f"<b>Заявка [{d['type']}]:</b>\n\n"
            f"Товар: {d['title']}\n"
            f"Сумма: {d['price']} {d['currency']}\n"
            f"Описание: {d['desc']}\n\n"
            f"<b>Контакты для связи:</b>\n"
            f"<tg-spoiler>👤 {d['contact']}</tg-spoiler>\n"  # Скрываем контакт спойлером
            f"<tg-spoiler>🔗 {d['link']}</tg-spoiler>\n\n"
            f"<i>Примите заявку, чтобы контакты стали видны и заявка закрепилась за вами!</i>"
        )
        
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Принять заявку", callback_data=f"accept_{d['id']}")],
            [InlineKeyboardButton(text="📞 Поддержка", url=f"https://t.me/твой_саппорт")]
        ])
        
        await call.message.answer(deal_text, reply_markup=kb, parse_mode="HTML")
    
    await call.answer()

# ================= ПРИНЯТИЕ ЗАЯВКИ =================
@dp.callback_query(F.data.startswith("accept_"))
async def accept_deal(call: CallbackQuery):
    user_id = call.from_user.id
    deal_id = call.data.split("_", 1)[1] 
    deal = deals_db.get(deal_id)

    if not deal:
        await call.answer("❌ Заявка не найдена или уже принята другим пользователем.", show_alert=True)
        return

    # Проверка: запущен ли бот продавца (обязательное условие)
    if not await is_bot_started(user_id):
        await call.answer(
            "⛔️ Вы не запустили бота для приема заявок!\n\n"
            "Перейдите по ссылке и нажмите Start:\n"
            "👉 https://t.me/ваш_новый_бот_username",
            show_alert=True
        )
        return

    # Меняем сообщение на "раскрытое" (убираем спойлеры)
    success_text = (
        f"<b>✅ Заявка [{deal['type']}] принята:</b>\n\n"
        f"Товар: {deal['title']}\n"
        f"Сумма: {deal['price']} {deal['currency']}\n"
        f"Описание: {deal['desc']}\n\n"
        f"<b>Контакты для связи:</b>\n"
        f"👤 {deal['contact']}\n"
        f"🔗 {deal['link']}\n\n"
        f"<i>Заявка официально закреплена за вами. Пожалуйста, свяжитесь с клиентом.</i>"
    )
    
    # Меняем кнопки (убираем кнопку "Принять")
    new_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 Поддержка", url=f"https://t.me/твой_саппорт")]
    ])
    
    await call.message.edit_text(success_text, reply_markup=new_kb, parse_mode="HTML")
    
    # Убираем заявку из базы (чтобы другие не могли её принять)
    del deals_db[deal_id]
    
    # Уведомляем пользователя
    await call.answer("✅ Заявка успешно принята! Контакты раскрыты.")

# ================= ЗАПУСК =================
async def main():
    print("Парсер запущен...")
    await dp.start_polling(parser_bot)

if __name__ == "__main__":
    asyncio.run(main())
