import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv

load_dotenv()

# ================= НАСТРОЙКИ =================
PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")  # Твой текущий бот
SELLER_BOT_TOKEN = "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0"  # Новый бот
DEALS_CHAT_ID = -1005989735543  # Новый чат для заявок

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
dp = Dispatcher()

# ================= ХРАНИЛИЩА =================
user_wallets = {}
user_cards = {}
deals_db = {}

# ================= ПРОВЕРКА ЗАПУСКА БОТА =================
async def is_bot_started(user_id: int) -> bool:
    """
    Проверяем, нажал ли пользователь /start в НОВОМ боте.
    Если бот не может написать пользователю — значит, Start не нажат.
    """
    try:
        await seller_bot.send_chat_action(chat_id=user_id, action="typing")
        return True
    except Exception:
        return False

# ================= СОСТОЯНИЯ =================
class Form(StatesGroup := None):
    pass

# ================= КЛАВИАТУРЫ =================
def main_menu_kb():
    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📥 Парсер заявок")],
            [KeyboardButton(text="👤 Профиль")],
            [KeyboardButton(text="📞 Поддержка")],
        ],
        resize_keyboard=True
    )

# ================= ОСНОВНОЙ ОБРАБОТЧИК ПАРСЕРА =================
@dp.message(F.text == "📥 Парсер заявок")
async def parser_menu(message: Message):
    # Проверяем, запущен ли новый бот
    if not await is_bot_started(message.from_user.id):
        await message.answer(
            "⛔️ <b>Вы не запустили бота для продавцов!</b>\n\n"
            f"👉 Перейдите по ссылке и нажмите <b>Start</b>:\n"
            f"https://t.me/ваш_новый_бот_username\n\n"
            "Без этого вы не сможете принимать заявки, так как раскрытые данные приходят именно туда.",
            parse_mode="HTML"
        )
        return

    await message.answer("Меню парсера открыто. Здесь будут заявки...", reply_markup=main_menu_kb())

# ================= ПРИНЯТИЕ ЗАЯВКИ (ИЗ ПАРСЕРА) =================
# Предположим, у тебя есть инлайн-кнопка "Принять заявку" с callback_data="accept_deal_123"
@dp.callback_query(F.data.startswith("accept_deal_"))
async def accept_deal(call: CallbackQuery):
    user_id = call.from_user.id
    deal_id = call.data.split("_")[-1]

    # 1. Проверка запуска нового бота
    if not await is_bot_started(user_id):
        await call.answer(
            "⛔️ Сначала запустите бота для продавцов: https://t.me/ваш_новый_бот_username",
            show_alert=True
        )
        return

    # 2. Логика принятия (имитация)
    deal_data = {
        "id": deal_id,
        "status": "accepted",
        "buyer": "Иван (id: 123456)",
        "amount": "5000 RUB",
        "details": "Реквизиты: 2202 2000 0000 0000"
    }

    # 3. Отправка в новый чат заявок
    try:
        await seller_bot.send_message(
            chat_id=DEALS_CHAT_ID,
            text=(
                f"📥 <b>Новая раскрытая заявка</b>\n\n"
                f"ID: {deal_data['id']}\n"
                f"Покупатель: {deal_data['buyer']}\n"
                f"Сумма: {deal_data['amount']}\n"
                f"Детали: {deal_data['details']}"
            ),
            parse_mode="HTML"
        )
    except Exception as e:
        await call.message.answer("Ошибка отправки в новый чат заявок. Проверьте права бота.")
        return

    # 4. Уведомление пользователю
    await call.message.edit_text(f"✅ Заявка {deal_id} принята! Данные отправлены в чат.")
    await call.answer("Успешно!")

# ================= ЗАПУСК =================
async def main():
    print("Парсер-бот запущен...")
    await dp.start_polling(parser_bot)

if __name__ == "__main__":
    asyncio.run(main())
