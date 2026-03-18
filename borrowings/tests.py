import datetime
from unittest.mock import patch, MagicMock

from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from django.urls import reverse
from django.core.exceptions import ValidationError

from book.models import Book
from borrowings.models import Borrowing

User = get_user_model()


class BorrowingModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(email="user@test.com", password="123")

        self.book = Book.objects.create(
            title="Test Book", author="Author", inventory=3, daily_fee=2
        )

    def test_expected_return_date_before_borrow_date(self):
        borrowing = Borrowing(
            user=self.user, book=self.book, expected_return_date=timezone.now().date()
        )

        borrowing.borrow_date = timezone.now().date()

        with self.assertRaises(ValidationError):
            borrowing.clean()

    def test_actual_return_before_borrow(self):
        borrowing = Borrowing(
            user=self.user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=5),
            actual_return_date=timezone.now().date() - datetime.timedelta(days=1),
        )

        borrowing.borrow_date = timezone.now().date()

        with self.assertRaises(ValidationError):
            borrowing.clean()


class BorrowingAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(email="user@test.com", password="123")

        self.admin = User.objects.create_user(
            email="admin@test.com", password="123", is_staff=True
        )

        self.book = Book.objects.create(
            title="Test Book", author="Author", inventory=2, daily_fee=3
        )

        self.url = reverse("borrowings:borrowing-list")

    @patch("borrowings.views.new_borrowing_notification.delay")
    @patch("borrowings.views.create_checkout_session")
    def test_create_borrowing_authenticated(self, mock_checkout, mock_notification):
        self.client.force_authenticate(self.user)

        mock_checkout.return_value = MagicMock(session_url="http://test-checkout-url")

        data = {
            "book": self.book.id,
            "expected_return_date": (
                timezone.now().date() + datetime.timedelta(days=3)
            ),
        }

        response = self.client.post(self.url, data)

        self.assertEqual(response.status_code, 201)

        self.assertEqual(Borrowing.objects.count(), 1)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 1)
