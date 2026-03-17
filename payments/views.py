import stripe
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import serializers
from rest_framework.viewsets import ModelViewSet

from payments.models import Payments
from payments.serializers import PaymentsSerializer


@extend_schema_view(
    list=extend_schema(
        summary="List payments",
        description=(
            "Return payments available to the current user. "
            "Regular users see only payments for their own borrowings. "
            "Staff users see all payments."
        ),
        responses={200: PaymentsSerializer(many=True)},
    ),
    retrieve=extend_schema(
        summary="Retrieve payment",
        description="Return a single payment object.",
        responses={200: PaymentsSerializer},
    ),
)
class PaymentsViewSet(ModelViewSet):
    serializer_class = PaymentsSerializer
    queryset = Payments.objects.select_related("borrowing__user", "borrowing__book")
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return self.queryset

        return self.queryset.filter(borrowing__user=user)

    @action(detail=False, methods=["GET"], url_path="success")
    @extend_schema(
        summary="Confirm successful Stripe payment",
        description=(
            "Use the Stripe `session_id` query parameter after a successful checkout. "
            "If Stripe reports the session as paid, the local payment status is "
            "updated to `PAID`."
        ),
        parameters=[
            OpenApiParameter(
                name="session_id",
                type=str,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Stripe Checkout Session ID.",
            )
        ],
        responses={
            200: inline_serializer(
                name="PaymentSuccessResponse",
                fields={"detail": serializers.CharField()},
            ),
            400: OpenApiResponse(
                description="Missing session id or payment is not completed."
            ),
        },
    )
    def success(self, request, *args, **kwargs):
        session_id = request.query_params.get("session_id")

        if not session_id:
            return Response({"detail": "Session id missing"}, status=400)

        session = stripe.checkout.Session.retrieve(session_id)

        if session.payment_status != "paid":
            return Response({"detail": "Payment not completed"}, status=400)

        payment = Payments.objects.get(session_id=session_id)
        payment.status = Payments.Status.PAID
        payment.save(update_fields=["status"])

        return Response(
            {
                "detail": "Payment successful. "
                "You can complete it later. "
                "The session is valid for 24 hours.",
            },
            status=200,
        )

    @action(detail=False, methods=["GET"], url_path="cancel")
    @extend_schema(
        summary="Handle canceled Stripe payment",
        description=(
            "Return a message for canceled payment flow. This endpoint does not "
            "modify the payment object and is intended as a cancel redirect target."
        ),
        responses={
            400: inline_serializer(
                name="PaymentCancelResponse",
                fields={"detail": serializers.CharField()},
            )
        },
    )
    def cancel(self, request, *args, **kwargs):
        return Response({"detail": "Payment canceled"}, status=400)
