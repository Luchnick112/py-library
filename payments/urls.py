from rest_framework import routers

from payments.views import PaymentsViewSet

app_name = "payments"

router = routers.DefaultRouter()
router.register("", PaymentsViewSet, basename="payments")

urlpatterns = router.urls
