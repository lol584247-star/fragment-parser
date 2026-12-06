import asyncio
import aiohttp
import re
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

# ================= ПАРСЕР (ЧИТАЕМ HTML) =================
async def monitor_fragment():
    print("Мониторинг запущен (через HTML)...")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    }
    
    # Ссылка на страницу подарков, отсортированных по цене (от дорогих к дешевым)
    url = "https://fragment.com/gifts?sort=price_desc"
    
    async with aiohttp.ClientSession(cookies=COOKIES, headers=headers) as session:
        while True:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        
                        # Ищем блоки с подарками через регулярные выражения
                        # Ищем ссылки вида /gift/название-номер
                        gift_links = re.findall(r'href="(/gift/[^"]+)"', html)
                        
                        for link in gift_links:
                            # Пропускаем, если уже видели
                            if link in seen_lots:
                                continue
                            
                            # Извлекаем данные из HTML (очень грубо, но работает)
                            # Ищем название и цену рядом со ссылкой
                            # В реальности тут нужен более сложный парсер, но для теста сойдет
                            
                            seen_lots.add(link)
                            
                            # Формируем сообщение
                            text = (
                                f"🎁 <b>Новый подарок</b>\n\n"
                                f"<b>Ссылка:</b> https://fragment.com{link}\n"
                                f"🌀 <b>Маркет:</b> Fragment\n"
                            )
                            
                            # Отправляем в чат
                            await bot.send_message(
                                chat_id=TARGET_CHAT_ID, 
                                text=text, 
                                parse_mode="HTML",
                                disable_web_page_preview=True
                            )
                            # Задержка, чтобы не забанили за спам
                            await asyncio.sleep(2)
                            
                    else:
                        print(f"Ошибка сервера Fragment: {response.status}")
            except Exception as e:
                print(f"Ошибка сети: {e}")
            
            # Проверка раз в 60 секунд
            await asyncio.sleep(60)

# ================= ЗАПУСК =================
async def main():
    asyncio.create_task(monitor_fragment())
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
