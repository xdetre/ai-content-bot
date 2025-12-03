import logging
from openai import OpenAI
import asyncio

async def generate_text(model: str, api_key: str, text: str):
    logging.info(f"Вызов генерации модели {model} с текстом: {text[:50]}")

    # Увеличиваем таймаут для API до 2 минут (120 секунд)
    # В OpenAI SDK timeout можно передать как число (float)
    api_timeout = 120.0
    
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com/v1",
        timeout=api_timeout
    )

    try:
        logging.info("Начало генерации текста через DeepSeek API...")
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": text}],
                timeout=api_timeout
            )
        )

        result = response.choices[0].message.content
        logging.info(f"Генерация завершена успешно. Длина результата: {len(result)} символов")
        return {"result": result}

    except Exception as e:
        logging.error(f"Ошибка при генерации: {type(e).__name__}: {e}", exc_info=True)
        error_msg = str(e)
        if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
            return {"error": "Превышено время ожидания ответа от API генерации. Попробуйте позже или сократите запрос."}
        return {"error": f"Ошибка при генерации текста: {error_msg}"}