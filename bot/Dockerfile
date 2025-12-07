FROM python:3.12-slim

WORKDIR /app

# Копируем requirements.txt из корня
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Копируем код бота
COPY bot ./bot

CMD ["python", "bot/bot.py"]
