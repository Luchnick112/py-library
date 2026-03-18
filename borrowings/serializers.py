from django.contrib.auth import get_user_model
from rest_framework import serializers

from book.serializers import BookSerializer
from borrowings.models import Borrowing
from payments.serializers import PaymentsSerializer


class BorrowingUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ("id", "email")


class BorrowingSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True, many=False)
    user = BorrowingUserSerializer(read_only=True, many=False)
    payments = PaymentsSerializer(read_only=True, many=True)

    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
            "book",
            "user",
            "payments",
        )


class BorrowingCreateSerializer(serializers.ModelSerializer):
    expected_return_date = serializers.DateField(input_formats=["%d.%m.%Y", "%Y-%m-%d"])

    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "book",
        )
