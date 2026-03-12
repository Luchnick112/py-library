from celery import shared_task
from django.utils import timezone

import borrowings
from services.telegram import telegram_bot_message
from borrowings.models import Borrowing


@shared_task
def new_borrowing_notification(message: str) -> None:
    telegram_bot_message(message)


@shared_task
def overdue_borrowing_notification() -> str:
    """Notification if expected_return_date is today or earlier and the book is still not returned"""
    today = timezone.now().date()
    overdue_borrowings = Borrowing.objects.filter(
        expected_return_date__gte=today, actual_return_date__isnull=True
    )
    if not overdue_borrowings.exists():
        return "No overdue borrowings found."

    for borrowing in overdue_borrowings:
        message = (
            f"❗ Просрочена позика книги\n"
            f"Книга: {borrowing.book.title}\n"
            f"Користувач: {borrowing.user.email}\n"
            f"Дата позики: {borrowing.borrow_date}\n"
            f"Очікувана дата повернення: {borrowing.expected_return_date}"
        )
        telegram_bot_message(message)

    return f"Notified about {overdue_borrowings.count()} overdue borrowings."


@shared_task
def return_borrowing_notification(borrowing_id) -> str:
    borrowing = Borrowing.objects.get(id=borrowing_id)
    message = (
        f"✅ Книгу повернуто\n"
        f"Книга: {borrowing.book.title}\n"
        f"Користувач: {borrowing.user.email}\n"
        f"Дата позики: {borrowing.borrow_date}\n"
        f"Дата повернення: {borrowing.actual_return_date}"
    )
    telegram_bot_message(message)
