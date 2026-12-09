import asyncio
import logging
import sys

# ============================================================
# НАСТРОЙКА ЛОГИРОВАНИЯ (делаем это ДО всех импортов проекта)
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ============================================================
# ВАША ОСНОВНАЯ ЛОГИКА (асинхронная)
# ============================================================
async def main():
    """
    Здесь запускается ваш Telegram-бот / парсер.
    Замените содержимое на свой код.
    """
    tasks = []
    try:
        # ----------------------------------------------------
        # ВСТАВЬТЕ СЮДА СВОЙ КОД ЗАПУСКА БОТА
        # Например:
        # from aiogram import Bot, Dispatcher
        # bot = Bot(token="...")
        # dp = Dispatcher()
        # await dp.start_polling(bot)
        # ----------------------------------------------------
        logger.info("Бот запущен")

        # Если у вас есть фоновые задачи — добавляйте их так:
        # tasks.append(asyncio.create_task(some_background_task()))

        # Держим бота в работе (заглушка — замените на свой цикл)
        await asyncio.Event().wait()

    except asyncio.CancelledError:
        logger.info("Получена отмена — завершаемся корректно")
        raise
    except Exception as e:
        # Логируем, но не даём логгеру упасть
        try:
            logger.error(f"Критическая ошибка в main(): {e}", exc_info=True)
        except Exception:
            print(f"Критическая ошибка (логгер недоступен): {e}", file=sys.stderr)
        raise
    finally:
        # ----------------------------------------------------
        # КОРРЕКТНОЕ ЗАВЕРШЕНИЕ ФОНОВЫХ ЗАДАЧ
        # ----------------------------------------------------
        for t in tasks:
            if not t.done():
                t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        logger.info("Фоновые задачи остановлены")


# ============================================================
# ТОЧКА ВХОДА С ЗАЩИТОЙ ОТ "sys.meta_path is None"
# ============================================================
if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # «Тихий» обработчик исключений цикла событий:
    # предотвращает попытку логирования во время shutdown
    loop.set_exception_handler(lambda loop, context: None)

    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        logger.info("Остановка по Ctrl+C")
    except Exception as e:
        try:
            logger.error(f"Фатальная ошибка: {e}", exc_info=True)
        except Exception:
            print(f"Фатальная ошибка: {e}", file=sys.stderr)
    finally:
        # === ГЛАВНЫЙ ФИКС ===
        # Закрываем логи ДО того, как Python начнёт выгружать модули
        logging.shutdown()
        try:
            loop.close()
        except Exception:
            pass
