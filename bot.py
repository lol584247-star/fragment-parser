import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart

load_dotenv()

# ================= НАСТРОЙКИ =================
PARSER_BOT_TOKEN = os.getenv("PARSER_BOT_TOKEN")
# Бот, который будет присылать заявки в ЛС
SELLER_BOT_TOKEN = os.getenv("SELLER_BOT_TOKEN", "9155033961:AAF0Ni8E--SjYtJZMevwCPC3RK83FVZOtb0")
# Канал, куда парсер постит заявки
DEALS_CHANNEL_ID = int(os.getenv("DEALS_CHANNEL_ID", "-1005905704466"))

if not PARSER_BOT_TOKEN:
    raise ValueError("Добавь PARSER_BOT_TOKEN в переменные!")

parser_bot = Bot(token=PARSER_BOT_TOKEN)
seller_bot = Bot(token=SELLER_BOT_TOKEN)
dp = Dispatcher()

# Хранилище заявок (в памяти)
deals_db = {}

# ================= ЗАГЛУШКА ПАРСИНГА =================
# В реальности здесь будет код, который парсит твой маркет и выдает новые лоты
async def get_new_deals():
    return [
        {
            "id": "gift_1", 
            "gift_name": "Lunar Snake", 
            "search": "#59",
            "price": "390", 
            "market": "TG-маркет", 
            "contact": "@nft_buyer", 
            "link": "https://t.me/nft_market/1"
        },
        {
            "id": "gift_2", 
            "gift_name": "Big Year", 
            "search": "#59",
            "price": "400", 
            "market": "TG-маркет", 
            "contact": "@stars_seller", 
            "link": "https://t.me/stars_market/2"
        },
    ]

# ================= КЛАВИАТУРЫ =================
def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Выгрузить заявки в канал", callback_data="push_deals")],
        [InlineKeyboardButton(text="📞 Поддержка", url="https://t.me/твой_саппорт")]
    ])

# ================= СТАРТ =================
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "👋 Привет! Это панель управления парсером.\n"
        "Нажми кнопку ниже, чтобы запустить парсинг и отправить новые лоты в канал.",
        reply_markup=main_menu_kb()
    )

# ================= ПУБЛИКАЦИЯ В КАНАЛ =================
@dp.callback_query(F.data == "push_deals")
async def push_deals(call: CallbackQuery):
    deals = await get_new_deals()
    
    if not deals:
        await call.message.answer("Новых заявок нет.")
        return

    for d in deals:
        # Сохраняем в базу
        deals_db[d["id"]] = d
        
        # Формируем сообщение в точности как на 1 скрине
        text = (
            f"📦 <b>Поиск: {d['search']}</b>\n\n"
            f"Название: {d['gift_name']}\n\n"
            f"⭐ Цена: {d['price']} ⭐\n"
            f"🌀 Маркет: {d['market']}\n"
            f"🦣 Мохнатый: <tg-spoiler>{d['contact']}</tg-spoiler>"
        )
        
        # Зеленая кнопка
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="ОТПИСАЛ", callback_data=f"accept_{d['id']}", style="success")]
        ])
        
        try:
            # Отправляем в канал через бота-продавца, чтобы он мог обрабатывать клики
            await seller_bot.send_message(
                chat_id=DEALS_CHANNEL_ID,
                text=text,
                reply_markup=kb,
                parse_mode="HTML"
            )
        except Exception as e:
            await call.message.answer(f"Ошибка публикации в канал: {e}")

    await call.message.answer("✅ Заявки успешно опубликованы в канале.")
    await call.answer()

# ================= ОБРАБОТКА НАЖАТИЯ "ОТПИСАЛ" =================
# Этот хендлер должен обрабатываться БОТОМ-ПРОДАВЦОМ (так как он автор сообщения в канале)
# Но чтобы обработать клик, мы используем polling от бота-продавца.
# Для простоты в одном файле мы слушаем оба бота, либо делаем это через отдельный диспетчер.

# Создаем второй диспетчер для бота-продавца
seller_dp = Dispatcher()

@seller_dp.callback_query(F.data.startswith("accept_"))
async def accept_gift(call: CallbackQuery):
    user_id = call.from_user.id
    deal_id = call.data.split("_", 1)[1] 
    deal = deals_db.get(deal_id)

    # Если заявки нет в базе — значит ее уже забрали
    if not deal:
        await call.answer("Подарок уже занят!", show_alert=True)
        return

    # Забираем заявку из базы (блокируем для других)
    del deals_db[deal_id]

    # 1. Меняем кнопку в канале на красную "ЗАНЯТО"
    try:
        red_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="ЗАНЯТО", callback_data="already_taken", style="danger")]
        ])
        await call.message.edit_reply_markup(reply_markup=red_kb)
    except Exception:
        pass

    # 2. Отправляем полные данные в ЛС пользователю
    text_ls = (
        f"🎁 <b>Новый подарок!</b>\n\n"
        f"📦 Поиск: {deal['search']}\n\n"
        f"Название: {deal['gift_name']}\n"
        f"⭐ Цена: {deal['price']} ⭐\n"
        f"🌀 Маркет: {deal['market']}\n"
        f"🦣 Мохнатый: {deal['contact']}\n"
        f"🔗 Ссылка: {deal['link']}"
    )
    
    kb_ls = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🦣 Открыть мамонта", url=f"https://t.me/{deal['contact'].replace('@', '')}")],
        [InlineKeyboardButton(text="📝 Написать", url=f"https://t.me/{deal['contact'].replace('@', '')}")]
    ])

    try:
        await call.bot.send_message(chat_id=user_id, text=text_ls, reply_markup=kb_ls, parse_mode="HTML")
        await call.answer("✅ Успешно! Данные отправлены в ЛС.")
    except Exception:
        await call.answer("⚠️ Я не могу написать вам в ЛС. Нажмите /start у бота-продавца!", show_alert=True)

# Обработка клика по уже занятой кнопке
@seller_dp.callback_query(F.data == "already_taken")
async def already_taken(call: CallbackQuery):
    await call.answer("Подарок уже занят!", show_alert=True)

# ================= ЗАПУСК ОБОИХ БОТОВ =================
async def main():
    print("Запуск парсера и бота-продавца...")
    # Запускаем polling сразу для двух ботов
    await asyncio.gather(
        dp.start_polling(parser_bot),
        seller_dp.start_polling(seller_bot)
    )

if __name__ == "__main__":
    asyncio.run(main())
