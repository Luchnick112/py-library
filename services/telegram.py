import django
import requests

from django.conf import settings
from dotenv import load_dotenv

load_dotenv()
django.setup()


def telegram_bot_message(message: str) -> None:
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }

    try:
        response = requests.post(url, data=payload, timeout=10)
        print(response.json())
    except requests.RequestException as e:
        print(f"Telegram error: {e}")


if __name__ == "__main__":
    telegram_bot_message("Привіт!")
