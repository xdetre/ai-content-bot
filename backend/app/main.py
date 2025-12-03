from fastapi import FastAPI
from pydantic import BaseModel

from dotenv import load_dotenv
from backend.app.services.generator import generate_text

import os, asyncio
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

class TextIn(BaseModel):
    text: str
    api_key: str

@app.get("/ping")
async def root():
    return {"message": "pong"}


@app.post("/generate")
async def generate(payload: TextIn):
    logging.info(f"Запрос на генерацию: text={payload.text[:50]}")
    return await generate_text("deepseek-chat", payload.api_key, payload.text)
