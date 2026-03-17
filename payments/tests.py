import datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from book.models import Book
from borrowings.models import Borrowing
from payments.models import Payments
from payments.services import create_checkout_session


PAYMENTS_URL = reverse("payments:payments-list")
SUCCESS_URL = reverse("payments:payments-success")
CANCEL_URL = reverse("payments:payments-cancel")


class CreateCheckoutSessionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="user@test.com", password="testpass123"
        )
        self.book = Book.objects.create(
            title="Test Book",
            author="Author",
            inventory=3,
            daily_fee=Decimal("5.00"),
        )
        self.borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=3),
        )

    @patch("payments.services.stripe.checkout.Session.create")
    def test_create_checkout_session_creates_payment(self, mock_session_create):
        mock_session_create.return_value = MagicMock(
            id="sess_123",
            url="http://checkout-session-url",
        )

        payment = create_checkout_session(
            borrowing=self.borrowing,
            success_url="http://testserver/api/payments/success/",
            cancel_url="http://testserver/api/payments/cancel/",
        )

        self.assertEqual(Payments.objects.count(), 1)
        self.assertEqual(payment.status, Payments.Status.PENDING)
        self.assertEqual(payment.type, Payments.Type.PAYMENT)
        self.assertEqual(payment.borrowing, self.borrowing)
        self.assertEqual(payment.session_id, "sess_123")
        self.assertEqual(payment.session_url, "http://checkout-session-url")
        self.assertEqual(payment.money_to_pay, Decimal("15.00"))

    @patch("payments.services.stripe.checkout.Session.create")
    def test_create_checkout_session_with_custom_amount(self, mock_session_create):
        mock_session_create.return_value = MagicMock(
            id="sess_456",
            url="http://fine-session-url",
        )

        payment = create_checkout_session(
            borrowing=self.borrowing,
            success_url="http://testserver/api/payments/success/",
            cancel_url="http://testserver/api/payments/cancel/",
            payment_type=Payments.Type.FINE,
            custom_amount=Decimal("22.50"),
            product_name="Fine payment",
        )

        self.assertEqual(payment.type, Payments.Type.FINE)
        self.assertEqual(payment.money_to_pay, Decimal("22.50"))


class PaymentsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="user@test.com", password="testpass123"
        )
        self.other_user = get_user_model().objects.create_user(
            email="other@test.com", password="testpass123"
        )
        self.admin = get_user_model().objects.create_user(
            email="admin@test.com", password="testpass123", is_staff=True
        )
        self.book = Book.objects.create(
            title="Test Book",
            author="Author",
            inventory=4,
            daily_fee=Decimal("4.00"),
        )
        self.borrowing = Borrowing.objects.create(
            user=self.user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=4),
        )
        self.other_borrowing = Borrowing.objects.create(
            user=self.other_user,
            book=self.book,
            expected_return_date=timezone.now().date() + datetime.timedelta(days=5),
        )
        self.payment = Payments.objects.create(
            borrowing=self.borrowing,
            session_url="http://payment-1",
            session_id="sess_user_1",
            money_to_pay=Decimal("16.00"),
        )
        self.other_payment = Payments.objects.create(
            borrowing=self.other_borrowing,
            session_url="http://payment-2",
            session_id="sess_other_1",
            money_to_pay=Decimal("20.00"),
        )

    def test_list_payments_requires_authentication(self):
        response = self.client.get(PAYMENTS_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_payments_for_regular_user(self):
        self.client.force_authenticate(self.user)

        response = self.client.get(PAYMENTS_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.payment.id)

    def test_list_payments_for_admin(self):
        self.client.force_authenticate(self.admin)

        response = self.client.get(PAYMENTS_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    @patch("payments.views.stripe.checkout.Session.retrieve")
    def test_success_marks_payment_as_paid(self, mock_session_retrieve):
        self.client.force_authenticate(self.user)
        mock_session_retrieve.return_value = MagicMock(payment_status="paid")

        response = self.client.get(SUCCESS_URL, {"session_id": self.payment.session_id})

        self.payment.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.payment.status, Payments.Status.PAID)

    def test_success_without_session_id_fails(self):
        self.client.force_authenticate(self.user)

        response = self.client.get(SUCCESS_URL)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "Session id missing")

    @patch("payments.views.stripe.checkout.Session.retrieve")
    def test_success_when_payment_not_completed(self, mock_session_retrieve):
        self.client.force_authenticate(self.user)
        mock_session_retrieve.return_value = MagicMock(payment_status="unpaid")

        response = self.client.get(SUCCESS_URL, {"session_id": self.payment.session_id})

        self.payment.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.payment.status, Payments.Status.PENDING)

    def test_cancel_returns_error_response(self):
        self.client.force_authenticate(self.user)

        response = self.client.get(CANCEL_URL)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "Payment canceled")
