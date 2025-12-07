import os
import time
import httpx
import asyncio
import logging

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# ---------------------------------------
#   ЛОГИРОВАНИЕ
# ---------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ---------------------------------------
#   ENV
# ---------------------------------------
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
BACKEND_URL = os.getenv("BACKEND_URL")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ---------------------------------------
#   КНОПКИ
# ---------------------------------------
start_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="🔑 Сохранить ключ", callback_data="set_key")],
        [InlineKeyboardButton(text="✨ Генерировать текст", callback_data="gen_text")]
    ]
)

# ---------------------------------------
#   FSM STATES
# ---------------------------------------
class UserState(StatesGroup):
    waiting_key = State()
    waiting_text = State()


# ---------------------------------------
#   /start
# ---------------------------------------
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "👋 Привет! Я AI-контент бот.\n\n"
        "Выберите действие:",
        reply_markup=start_kb
    )


# =======================================
#     🔑  СОХРАНЕНИЕ API-КЛЮЧА
# =======================================

@dp.callback_query(F.data == "set_key")
async def ask_key(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите ваш API-ключ:")
    await state.set_state(UserState.waiting_key)


@dp.message(UserState.waiting_key)
async def save_key(message: types.Message, state: FSMContext):
    key = message.text
    user_id = message.from_user.id

    url = f"{BACKEND_URL}/user/set_key"
    logger.info(f"Отправка ключа пользователя {user_id}")

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json={"telegram_id": user_id, "api_key": key})

        if resp.status_code != 200:
            return await message.answer(f"❌ Ошибка сохранения ключа:\n{resp.text}")

        await message.answer("✅ Ключ сохранён!")

    except Exception as e:
        await message.answer(f"❌ Не удалось соединиться с backend\n{e}")

    await state.clear()


# =======================================
#     ✨  ГЕНЕРАЦИЯ ТЕКСТА
# =======================================

@dp.callback_query(F.data == "gen_text")
async def ask_text(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите текст для генерации:")
    await state.set_state(UserState.waiting_text)


@dp.message(UserState.waiting_text)
async def generate_text(message: types.Message, state: FSMContext):
    text = message.text
    user_id = message.from_user.id

    url = f"{BACKEND_URL}/generate"
    timeout = httpx.Timeout(180.0, connect=10.0)

    async def keep_typing():
        while True:
            await asyncio.sleep(5)
            try:
                await message.bot.send_chat_action(message.chat.id, "typing")
            except:
                break

    typing_task = asyncio.create_task(keep_typing())
    start_time = time.time()

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, json={"telegram_id": user_id, "text": text})

        if resp.status_code != 200:
            await message.answer(f"❌ Ошибка:\n{resp.text[:300]}")
            return

        data = resp.json()

        if "error" in data:
            await message.answer(f"❌ {data['error']}")
            return

        await message.answer(f"✨ Результат:\n\n{data['result']}")

    except Exception as e:
        await message.answer(f"❌ Ошибка запроса:\n{e}")

    finally:
        typing_task.cancel()
        await state.clear()


# ---------------------------------------
#   MAIN
# ---------------------------------------
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
