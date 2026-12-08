import asyncio
import os
import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

load_dotenv()

# ================= НАСТРОЙКИ =================
PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")  # Токен этого бота-парсера
SELLER_BOT_TOKEN = os.getenv("SELLER_BOT_TOKEN", "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0")
DEALS_CHAT_ID = int(os.getenv("DEALS_CHAT_ID", "-1005989735543"))

if not PARSER_BOT_TOKEN:
    raise ValueError("Добавь PARSER_BOT_TOKEN в переменные Railway!")

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
dp = Dispatcher()

# Временное хранилище заявок (в реальном проекте лучше БД)
deals_db = {}

class Form(StatesGroup):
    waiting_accept = State()

# ================= ПРОВЕРКА ЗАПУСКА НОВОГО БОТА =================
async def is_bot_started(user_id: int) -> bool:
    try:
        # Пытаемся отправить статус "печатает" — если бот заблокирован, будет ошибка
        await seller_bot.send_chat_action(chat_id=user_id, action="typing")
        return True
    except Exception:
        return False

# ================= ПАРСЕР ТГ-МАРКЕТА (ЗАГЛУШКА) =================
# Тут будет логика получения заявок. Я сделал эмуляцию, чтобы ты видел, как это работает.
async def fetch_new_deals():
    # В реальности здесь будет httpx.get(...) и BeautifulSoup
    return [
        {"id": "deal_001", "title": "Продам аккаунт Telegram", "price": "500 RUB", "user": "@seller_ivan", "link": "https://t.me/seller_ivan"},
        {"id": "deal_002", "title": "Куплю Stars", "price": "1000 RUB", "user": "@buyer_petr", "link": "https://t.me/buyer_petr"}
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
        "👋 Привет! Это бот-парсер.\n"
        "Нажми «Получить новые заявки», чтобы увидеть скрытые лоты.",
        reply_markup=main_menu_kb()
    )

# ================= ВЫДАЧА ЗАЯВОК =================
@dp.callback_query(F.data == "get_deals")
async def show_deals(call: CallbackQuery):
    deals = await fetch_new_deals()
    
    if not deals:
        await call.message.answer("Новых заявок нет.")
        return

    for d in deals:
        deals_db[d["id"]] = d
        # ВАЖНО: Скрываем юз и ссылку!
        text = (
            f"📦 <b>Заявка: {d['title']}</b>\n"
            f"💰 Цена: {d['price']}\n"
            f"👤 Продавец: <i>Скрыт</i>\n"
            f"🔗 Ссылка: <i>Скрыта</i>\n\n"
            f"<b>Примите заявку, чтобы увидеть контакты.</b>"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Принять заявку", callback_data=f"accept_{d['id']}")]
        ])
        await call.message.answer(text, reply_markup=kb, parse_mode="HTML")
    
    await call.answer()

# ================= ПРИНЯТИЕ ЗАЯВКИ =================
@dp.callback_query(F.data.startswith("accept_"))
async def accept_deal(call: CallbackQuery):
    user_id = call.from_user.id
    deal_id = call.data.split("_")[1]
    deal = deals_db.get(deal_id)

    if not deal:
        await call.answer("Заявка не найдена.", show_alert=True)
        return

    # 1. Проверяем, запущен ли бот продавца
    if not await is_bot_started(user_id):
        await call.answer(
            "⛔️ Вы не запустили бота продавца!\n"
            "Перейдите по ссылке и нажмите Start, иначе заявка не примется:\n"
            "https://t.me/ваш_новый_бот_username",
            show_alert=True
        )
        return

    # 2. Меняем текст в сообщении на раскрытый
    text = (
        f"📦 <b>Заявка принята: {deal['title']}</b>\n"
        f"💰 Цена: {deal['price']}\n"
        f"👤 Продавец: {deal['user']}\n"
        f"🔗 Ссылка: {deal['link']}\n\n"
        f"<i>Заявка закреплена за вами.</i>"
    )
    await call.message.edit_text(text, parse_mode="HTML")

    # 3. Отправляем данные в ЧАТ заявок (через БОТА ПРОДАВЦА)
    try:
        await seller_bot.send_message(
            chat_id=DEALS_CHAT_ID,
            text=(
                f"📥 <b>Новая раскрытая заявка!</b>\n\n"
                f"ID: {deal['id']}\n"
                f"Товар: {deal['title']}\n"
                f"Цена: {deal['price']}\n"
                f"Юзер: {deal['user']}\n"
                f"Ссылка: {deal['link']}\n"
                f"<b>Принял:</b> {call.from_user.first_name} ({user_id})"
            ),
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Ошибка отправки в чат: {e}")
        await call.message.answer("⚠️ Заявка принята, но не удалось отправить данные в чат. Проверьте права бота-продавца.")

    await call.answer("Успешно принято!")

# ================= ЗАПУСК =================
async def main():
    print("Бот-парсер запущен...")
    await dp.start_polling(parser_bot)

if __name__ == "__main__":
    asyncio.run(main())
