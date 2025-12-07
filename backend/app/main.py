from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from dotenv import load_dotenv

from backend.app.crud.user import create_or_update_user, get_user_by_telegram_id
from backend.app.db import get_session
from backend.app.services.generator import generate_text

import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, "logs/app.log")

import logging
logging.basicConfig(
    level=logging.INFO,
    filename=LOG_PATH,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

load_dotenv()

app = FastAPI()

class KeyIn(BaseModel):
    telegram_id: int
    api_key: str

class TextIn(BaseModel):
    telegram_id: int
    text: str

@app.get("/ping")
async def root():
    return {"message": "pong"}


@app.post("/user/set_key")
async def set_key(payload: KeyIn):
    async for session in get_session():
        user = await create_or_update_user(session, payload.telegram_id, payload.api_key)
        return {"status": "ok", "telegram_id": user.telegram_id}


@app.post("/generate")
async def generate(payload: TextIn):
    async for session in get_session():
        user = await get_user_by_telegram_id(session, payload.telegram_id)

        if not user:
            raise HTTPException(status_code=404, detail="API key not set for this user")
        
        logging.info(f"Запрос на генерацию: text={payload.text[:50]}")
        return await generate_text("deepseek-chat", user.api_key, payload.text)
