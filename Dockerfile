FROM python:3.12-slim
WORKDIR /app
COPY . .
CMD ["python3","telegram_bot.py"]
EXPOSE 3000
