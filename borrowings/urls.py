from django.urls import include, path
from rest_framework.routers import DefaultRouter

from borrowings.views import BorrowingsViewSet

router = DefaultRouter()
router.register("", BorrowingsViewSet, basename="borrowing")
urlpatterns = [
    path("", include(router.urls)),
]

app_name = "borrowings"
