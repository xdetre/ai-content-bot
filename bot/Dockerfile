FROM python:3.12

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY bot ./bot

ENV PYTHONPATH=/app

CMD ["python", "-m", "bot.bot"]