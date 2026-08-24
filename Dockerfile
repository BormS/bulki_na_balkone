FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot ./bot
COPY data ./data

# Сюда монтируется volume с файлом базы данных SQLite, чтобы данные
# переживали пересборку и обновление образа.
VOLUME ["/app/data"]

CMD ["python", "-m", "bot.main"]
