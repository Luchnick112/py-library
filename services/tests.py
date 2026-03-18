import datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from book.models import Book
from borrowings.models import Borrowing
from services.tasks import (
    new_borrowing_notification,
    overdue_borrowing_notification,
    return_borrowing_notification,
)


class ServicesTasksTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="user@test.com", password="testpass123"
        )
        self.book = Book.objects.create(
            title="Test Book", author="Author", inventory=3, daily_fee=5
        )

    @patch("services.tasks.telegram_bot_message")
    def test_new_borrowing_notification_sends_message(self, mock_telegram):
        message = "New borrowing created"

        new_borrowing_notification(message)

        mock_telegram.assert_called_once_with(message)

    @patch("services.tasks.telegram_bot_message")
    def test_overdue_borrowing_notification_sends_message_for_overdue_items(
        self, mock_telegram
    ):
        overdue_borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=1),
        )
        Borrowing.objects.filter(id=overdue_borrowing.id).update(
            borrow_date=timezone.now().date() - datetime.timedelta(days=3),
            expected_return_date=timezone.now().date() - datetime.timedelta(days=1),
        )
        Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=2),
        )

        result = overdue_borrowing_notification()

        mock_telegram.assert_called_once()
        self.assertIn(overdue_borrowing.book.title, mock_telegram.call_args.args[0])
        self.assertEqual(result, "Notified about 1 overdue borrowings.")

    @patch("services.tasks.telegram_bot_message")
    def test_overdue_borrowing_notification_without_overdue_items(self, mock_telegram):
        Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=2),
        )

        result = overdue_borrowing_notification()

        mock_telegram.assert_not_called()
        self.assertEqual(result, "No overdue borrowings found.")

    @patch("services.tasks.telegram_bot_message")
    def test_return_borrowing_notification_sends_message(self, mock_telegram):
        borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=3),
            actual_return_date=timezone.now().date(),
        )

        return_borrowing_notification(borrowing.id)

        mock_telegram.assert_called_once()
        self.assertIn(borrowing.book.title, mock_telegram.call_args.args[0])
