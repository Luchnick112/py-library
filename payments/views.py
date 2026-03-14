import stripe
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from borrowings.serializers import BorrowingSerializer
from payments.models import Payments
from payments.serializers import PaymentsSerializer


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
    def cancel(self, request, *args, **kwargs):
        return Response({"detail": "Payment canceled"}, status=400)
