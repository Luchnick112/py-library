from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from app import settings
from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer, BorrowingCreateSerializer
from payments.services import create_checkout_session
from services.tasks import new_borrowing_notification, return_borrowing_notification


class BorrowingsViewSet(viewsets.ModelViewSet):
    serializer_class = BorrowingSerializer
    queryset = Borrowing.objects.select_related("user", "book")
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self, *args, **kwargs):
        if self.action in ("list", "retrieve"):
            return BorrowingSerializer
        return BorrowingCreateSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset.all()
        user_id = self.request.query_params.get("user_id")
        is_active = self.request.query_params.get("is_active")

        if is_active == "true":
            queryset = queryset.filter(actual_return_date__isnull=True)
        if is_active == "false":
            queryset = queryset.filter(actual_return_date__isnull=False)

        if user.is_staff:
            if user_id:
                return queryset.filter(user_id=user_id)
            return queryset
        return queryset.filter(user=user)

    def perform_create(self, serializer):
        with transaction.atomic():
            book = serializer.validated_data["book"]

            if book.inventory < 1:
                raise ValidationError("This book is currently unavailable.")

            book.inventory -= 1
            book.save()

            borrowing = serializer.save(user=self.request.user, book=book)

            success_url = (
                self.request.build_absolute_uri(reverse("payments:payments-success"))
                + "?session_id={CHECKOUT_SESSION_ID}"
            )
            cancel_url = self.request.build_absolute_uri(
                reverse("payments:payments-cancel")
            )

            payment = create_checkout_session(borrowing, success_url, cancel_url)

            message = (
                f"📚 <b>New Borrowing</b>\n"
                f"👤 User: {borrowing.user.email}\n"
                f"📖 Book: {borrowing.book.title}\n"
                f"📅 Borrowed: {borrowing.borrow_date}\n"
                f"📆 Expected return: {borrowing.expected_return_date}"
            )

            new_borrowing_notification.delay(message)

            return borrowing, payment
            # Response(
            #     {
            #         "borrowing": BorrowingSerializer(borrowing).data,
            #         "checkout_url": payment.session_url,
            #     },
            #     status=status.HTTP_201_CREATED,
            # )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        borrowing, payment = self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(
            {
                "borrowing": BorrowingSerializer(borrowing).data,
                "checkout_url": payment.session_url,
            },
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated],
        url_path="return",
    )
    def return_act(self, request, *args, **kwargs):
        borrowing = self.get_object()

        if borrowing.user != request.user:
            raise ValidationError("You do not have access to this resource")
        if borrowing.actual_return_date:
            raise ValidationError("This book has already been returned.")

        with transaction.atomic():
            borrowing.actual_return_date = timezone.now()

            borrowing.book.inventory += 1
            borrowing.book.save()
            borrowing.save()

            overdue_date = borrowing.actual_return_date - borrowing.expected_return_date
            overdue_days = overdue_date.days

            if overdue_days > 0:
                fine_amount = (
                    overdue_days * borrowing.book.daily_fee * settings.FINE_MULTIPLIER
                )

                success_url = (
                    self.request.build_absolute_uri(
                        reverse("payments:payments-success")
                    )
                    + "?session_id={CHECKOUT_SESSION_ID}"
                )
                cancel_url = self.request.build_absolute_uri(
                    reverse("payments:payments-cancel")
                )
                payment = create_checkout_session(
                    borrowing,
                    success_url,
                    cancel_url,
                    payment_type="FINE",
                    custom_amount=fine_amount,
                    product_name=f"Fine for overdue: {borrowing.book.title}",
                )
                return Response(
                    {
                        "detail": "Book returned with fine",
                        "fine_amount": fine_amount,
                        "checkout_url": payment.session_url,
                    },
                    status=status.HTTP_200_OK,
                )

            serializer = self.get_serializer(borrowing)

            return_borrowing_notification.delay(borrowing.id)

        return Response(
            {"details": "Book returned successfully.", "data": serializer.data},
            status=status.HTTP_200_OK,
        )
