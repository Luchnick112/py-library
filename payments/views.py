from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from payments.models import Payments
from payments.serializers import StripePaymentsSerializer


class PaymentsViewSet(ModelViewSet):
    serializer_class = StripePaymentsSerializer
    queryset = Payments.objects.select_related("borrowing")
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return self.queryset

        return self.queryset.filter(borrowing__user=self.request.user)
