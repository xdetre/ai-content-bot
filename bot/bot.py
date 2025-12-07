import httpx, asyncio, os, logging, time
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from dotenv import load_dotenv

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv()
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ------------------------------
#  /start
# ------------------------------
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "👋 Привет! Я AI-контент бот.\n\n"
        "Сначала сохрани свой API-ключ командой:\n"
        "/setkey ключ\n\n"
        "Потом используй /gen для генерации текста:\n"
        "/gen Напиши мне текст, который нужно продолжить или переписать.",
        parse_mode=None
    )

# ------------------------------
#  /setkey
# ------------------------------
@dp.message(Command("setkey"))
async def set_key(message: types.Message):
    user_id = message.from_user.id
    key = message.text.replace("/setkey", "").strip()

    if not key:
        await message.answer(
            "Отправь ключ вот так:\n"
            "/setkey ключ",
            parse_mode=None
        )
        return

    url = f"{BACKEND_URL}/user/set_key"
    logger.info(f"Отправка API-ключа для пользователя {user_id} на {url}")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                json={"telegram_id": user_id, "api_key": key},
            )

        if response.status_code != 200:
            await message.answer(
                f"❌ Не удалось сохранить ключ.\n"
                f"Код: {response.status_code}\n"
                f"{response.text[:300]}"
            )
            return

        await message.answer("✅ Ваш API-ключ сохранён!")

    except httpx.RequestError as e:
        await message.answer("❌ Не удалось соединиться с backend.\nПроверь, что сервер запущен.")

# ------------------------------
#  /gen
# ------------------------------
@dp.message(Command("gen"))
async def gen(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text.replace("/gen", "").strip()

    if not user_text:
        await message.answer("⚠️ Напиши текст после команды /gen")
        return

    await message.bot.send_chat_action(message.chat.id, "typing")

    url = f"{BACKEND_URL}/generate"
    timeout = httpx.Timeout(180.0, connect=10.0)
    start_time = time.time()

    async def keep_typing():
        while True:
            await asyncio.sleep(5)
            try:
                await message.bot.send_chat_action(message.chat.id, "typing")
            except:
                break

    typing_task = asyncio.create_task(keep_typing())

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json={"telegram_id": user_id, "text": user_text})

        elapsed = time.time() - start_time
        logger.info(f"Ответ от backend: {elapsed:.2f} секунды")

        if response.status_code == 404:
            data = response.json()
            if data.get("detail") == "API key not set for this user":
                await message.answer(
                    "❌ Для этого аккаунта ещё не сохранён API-ключ.\n"
                    "Используй команду:\n"
                    "/setkey ключ",
                    parse_mode=None
                )
                return

        if response.status_code != 200:
            await message.answer(f"❌ Backend вернул ошибку:\n{response.text[:300]}")
            return

        data = response.json()

        if "error" in data:
            await message.answer(f"❌ Ошибка:\n{data['error']}")
            return

        result = data.get("result")
        if not result:
            await message.answer("⚠️ Модель вернула пустой ответ.")
            return

        await message.answer(f"✨ Результат:\n{result}", parse_mode=None)

    finally:
        typing_task.cancel()
        try:
            await typing_task
        except:
            pass

# ------------------------------
#  MAIN
# ------------------------------
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
