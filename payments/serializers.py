from rest_framework import serializers

from payments.models import Payments


class StripePaymentsSerializer(serializers.Serializer):
    class Meta:
        model = Payments
        fields = (
            "id",
            "status",
            "type",
            "borrowing_id",
            "session_url",
            "session_id",
            "money_to_pay",
        )
