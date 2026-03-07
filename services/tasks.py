from celery import shared_task

from services.telegram import telegram_bot_message


@shared_task
def new_borrowing_notification(message: str) -> None:
    telegram_bot_message(message)
