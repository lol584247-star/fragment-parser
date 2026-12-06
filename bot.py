import asyncio
import aiohttp
import re
from bs4 import BeautifulSoup
from aiogram import Bot, Dispatcher, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

# ================= НАСТРОЙКИ =================
BOT_TOKEN = "9019252112:AAFOJtqYhU0IeV-cbsxUc6ysDndg1pFJQUQ"
TARGET_CHAT_ID = "-1005859310235"

COOKIES = {
    "stel_ssid": "1cbed1b77c89184c7b_9366196061713226465",
    "stel_token": "463bd17b99514db62d2e556eea7b0e6f463bd162463bd32e90f58de0c0ad5ee4593fb",
    "stel_ton_token": "Ujjj3a4wEzKQfXXaln8_FYMQ-cgoL0aafshx-9TbDn6DzfeBHwhJ2D-5tg1e-s_jCzbgxiozmDePHmn9w3zyT1e5JN2zlmY"
}

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
seen_lots = set()

# ================= ПАРСЕР =================
async def get_gift_details(session, link):
    """Заходит на страницу подарка, чтобы достать владельца"""
    url = f"https://fragment.com{link}"
    try:
        async with session.get(url) as response:
            if response.status == 200:
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Ищем username владельца (это примерный селектор, может отличаться)
                owner_tag = soup.find('a', class_='tm-wallet') # Или другой класс, где хранится ссылка на юзера
                if owner_tag:
                    return owner_tag.text.strip()
    except Exception as e:
        print(f"Ошибка при получении владельца: {e}")
    return "Неизвестен"

async def monitor_fragment():
    print("Мониторинг запущен...")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    }
    
    url = "https://fragment.com/gifts?sort=price_desc"
    
    async with aiohttp.ClientSession(cookies=COOKIES, headers=headers) as session:
        while True:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        gifts = soup.find_all('a', class_='tm-grid-item')
                        
                        for gift in gifts:
                            link = gift.get('href')
                            if not link or link in seen_lots:
                                continue
                            
                            seen_lots.add(link)
                            
                            name_tag = gift.find('span', class_='item-name')
                            num_tag = gift.find('span', class_='item-num')
                            price_tag = gift.find('div', class_='tm-grid-item-value')
                            
                            name = name_tag.text.strip() if name_tag else "Неизвестно"
                            num = num_tag.text.strip() if num_tag else ""
                            price = price_tag.text.strip() if price_tag else "Неизвестно"
                            price = re.sub(r'[^0-9.,]', '', price)
                            
                            # Достаем владельца (отдельный запрос)
                            owner = await get_gift_details(session, link)
                            
                            text = (
                                f"🎁 <b>Новый подарок</b>\n\n"
                                f"<b>Название:</b> {name}\n"
                                f"<b>Модель:</b> (неизвестно)\n"
                                f"<b>Символ:</b> (неизвестно)\n"
                                f"<b>Номер:</b> {num}\n\n"
                                f"⭐ <b>Цена:</b> {price} TON\n"
                                f"🌀 <b>Маркет:</b> Fragment\n"
                                f"🦣 <b>Владелец:</b> {owner}\n\n"
                                f"<a href='https://fragment.com{link}'>Ссылка на лот</a>"
                            )
                            
                            kb = InlineKeyboardMarkup(inline_keyboard=[
                                [InlineKeyboardButton(text="ЗАНЯТО", callback_data="btn_busy")],
                                [InlineKeyboardButton(text="ОТПИСАЛ", callback_data="btn_wrote")]
                            ])
                            
                            await bot.send_message(
                                chat_id=TARGET_CHAT_ID, 
                                text=text, 
                                parse_mode="HTML",
                                reply_markup=kb,
                                disable_web_page_preview=True
                            )
                            await asyncio.sleep(2)
                            
                    else:
                        print(f"Ошибка сервера Fragment: {response.status}")
            except Exception as e:
                print(f"Ошибка сети: {e}")
            
            await asyncio.sleep(60)

# ================= КНОПКИ =================
@dp.callback_query(F.data == "btn_wrote")
async def handle_wrote(call: CallbackQuery):
    await call.answer("Отписал", show_alert=True)

@dp.callback_query(F.data == "btn_busy")
async def handle_busy(call: CallbackQuery):
    await call.answer("Занято", show_alert=True)

# ================= ЗАПУСК =================
async def main():
    asyncio.create_task(monitor_fragment())
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
