from django.test import TestCase
from rest_framework.test import APIRequestFactory
from django.contrib.auth import get_user_model

from book.permissions import IsAdminOrReadOnly

User = get_user_model()


class IsAdminOrReadOnlyTests(TestCase):

    def setUp(self):
        self.factory = APIRequestFactory()
        self.permission = IsAdminOrReadOnly()
        self.user = User.objects.create_user(email="user@test.com", password="test123")
        self.admin = User.objects.create_user(
            email="admin", password="test123", is_staff=True
        )

    def test_safe_method_allowed(self):
        request = self.factory.get("/books/")
        request.user = self.user

        result = self.permission.has_permission(request, None)

        self.assertTrue(result)

    def test_post_denied_for_non_admin(self):
        request = self.factory.post("/books/")
        request.user = self.user

        result = self.permission.has_permission(request, None)

        self.assertFalse(result)

    def test_post_allowed_for_admin(self):
        request = self.factory.post("/books/")
        request.user = self.admin

        result = self.permission.has_permission(request, None)

        self.assertTrue(result)
