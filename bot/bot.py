import httpx
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.client.default import DefaultBotProperties
import asyncio, os, sys
import logging
import time

from dotenv import load_dotenv

from backend.app.crud.user import get_user_by_telegram_id, create_or_update_user
from backend.app.db import SessionLocal

# Настройка логированияя
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv()
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
TOKEN = os.getenv("BOT_TOKEN")

# Логируем URL бэкенда при старте
logger.info(f"BACKEND_URL установлен: {BACKEND_URL}")

bot = Bot(token=TOKEN,default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()



@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("Бот работает")


@dp.message(Command("setkey"))
async def set_key(message: types.Message):
    user_id = message.from_user.id
    key = message.text.replace("/setkey", "").strip()

    if not key:
        await message.answer("Отправь ключ вот так: /setkey <твой_api_key>")
        return

    async with SessionLocal() as session:
        await create_or_update_user(session, user_id, key)
    await message.answer("Ваш API-ключ сохранён!")


@dp.message(Command("gen"))
async def gen(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text.replace("/gen", "").strip()
    await message.bot.send_chat_action(message.chat.id, "typing")

    if not user_text:
        await message.answer("⚠️ Напиши текст после команды /gen")
        return

    async with SessionLocal() as session:
        user = await get_user_by_telegram_id(session, user_id)

    if user is None:
        await message.answer("Вы не сохранили API-ключ. Используйте /setkey <ваш ключ>")
        return

    api_key = user.api_key

    url = f"{BACKEND_URL}/generate"
    logger.info(f"Отправка запроса на {url} с текстом: {user_text[:50]}...")
    
    # Увеличиваем таймаут для генерации (до 3 минут)
    timeout = httpx.Timeout(180.0, connect=10.0)
    start_time = time.time()
    
    # Задача для периодического обновления статуса "typing"
    async def keep_typing():
        while True:
            await asyncio.sleep(5)  # Telegram требует обновлять статус каждые 5 секунд
            try:
                await message.bot.send_chat_action(message.chat.id, "typing")
            except:
                break
    
    typing_task = asyncio.create_task(keep_typing())
    
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                response = await client.post(
                    url,
                    json={"text": user_text, "api_key": api_key},
                    timeout=timeout
                )
                
                elapsed_time = time.time() - start_time
                logger.info(f"Получен ответ от бэкенда за {elapsed_time:.2f} секунд")

                # Если бэкенд вернул 4xx/5xx – сразу ошибка
                if response.status_code != 200:
                    logger.error(f"Backend вернул ошибку {response.status_code}: {response.text[:300]}")
                    await message.answer(
                        f"❌ Backend вернул ошибку {response.status_code}:\n{response.text[:300]}"
                    )
                    return

                data = response.json()
                logger.info("Успешно получен ответ от бэкенда")

                # Обрабатываем ответ бэкенда
                if "error" in data:
                    await message.answer(f"❌ Ошибка генерации:\n{data['error']}")
                    return

                await message.answer(f"✨ <b>Результат:</b>\n{data['result']}")

            except httpx.ConnectError as e:
                logger.error(f"Ошибка подключения к {url}: {e}")
                await message.answer(
                    f"❌ Не удалось подключиться к бэкенду.\n"
                    f"URL: {url}\n"
                    f"Проверьте, что бэкенд запущен и доступен."
                )
                return
            except httpx.TimeoutException as e:
                elapsed_time = time.time() - start_time
                logger.error(f"Таймаут при запросе к {url} после {elapsed_time:.2f} секунд: {e}")
                await message.answer(
                    "❌ Превышено время ожидания ответа от бэкенда (3 минуты).\n"
                    "Генерация может занять больше времени для длинных запросов. Попробуйте сократить текст или повторить попытку."
                )
                return
            except Exception as e:
                logger.error(f"Неожиданная ошибка при запросе: {type(e).__name__}: {e}")
                await message.answer(f"❌ Ошибка при запросе: {type(e).__name__}: {e}")
                return
    finally:
        # Останавливаем задачу обновления статуса
        typing_task.cancel()
        try:
            await typing_task
        except asyncio.CancelledError:
            pass


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
