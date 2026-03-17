from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient


CREATE_USER_URL = reverse("users:create")
MANAGE_USER_URL = reverse("users:manage")
TOKEN_URL = reverse("users:token_obtain_pair")
TOKEN_REFRESH_URL = reverse("users:token_refresh")
TOKEN_VERIFY_URL = reverse("users:token_verify")


class PublicUserApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_create_user_success(self):
        payload = {
            "email": "user@test.com",
            "password": "testpass123",
            "first_name": "Test",
            "last_name": "User",
        }

        response = self.client.post(CREATE_USER_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = get_user_model().objects.get(email=payload["email"])
        self.assertTrue(user.check_password(payload["password"]))
        self.assertNotIn("password", response.data)

    def test_create_user_with_existing_email_fails(self):
        payload = {"email": "user@test.com", "password": "testpass123"}
        get_user_model().objects.create_user(**payload)

        response = self.client.post(CREATE_USER_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_user_with_short_password_fails(self):
        payload = {"email": "user@test.com", "password": "1234"}

        response = self.client.post(CREATE_USER_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            get_user_model().objects.filter(email=payload["email"]).exists()
        )

    def test_retrieve_user_unauthorized(self):
        response = self.client.get(MANAGE_USER_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PrivateUserApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="user@test.com",
            password="testpass123",
            first_name="Initial",
            last_name="Name",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_retrieve_profile_success(self):
        response = self.client.get(MANAGE_USER_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertEqual(response.data["first_name"], self.user.first_name)
        self.assertEqual(response.data["last_name"], self.user.last_name)
        self.assertNotIn("password", response.data)

    def test_post_me_not_allowed(self):
        response = self.client.post(MANAGE_USER_URL, {})

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_update_user_profile(self):
        payload = {
            "first_name": "Updated",
            "last_name": "User",
            "password": "newpass123",
        }

        response = self.client.patch(MANAGE_USER_URL, payload)

        self.user.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.user.first_name, payload["first_name"])
        self.assertEqual(self.user.last_name, payload["last_name"])
        self.assertTrue(self.user.check_password(payload["password"]))

    def test_update_user_cannot_change_is_staff(self):
        response = self.client.patch(MANAGE_USER_URL, {"is_staff": True})

        self.user.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(self.user.is_staff)


class JwtUserApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.password = "testpass123"
        self.user = get_user_model().objects.create_user(
            email="user@test.com",
            password=self.password,
        )

    def test_create_token_for_user(self):
        payload = {"email": self.user.email, "password": self.password}

        response = self.client.post(TOKEN_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_create_token_with_invalid_credentials_fails(self):
        payload = {"email": self.user.email, "password": "wrong-password"}

        response = self.client.post(TOKEN_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_create_token_with_blank_password_fails(self):
        payload = {"email": self.user.email, "password": ""}

        response = self.client.post(TOKEN_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_refresh_token_success(self):
        token_response = self.client.post(
            TOKEN_URL, {"email": self.user.email, "password": self.password}
        )

        response = self.client.post(
            TOKEN_REFRESH_URL, {"refresh": token_response.data["refresh"]}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_verify_token_success(self):
        token_response = self.client.post(
            TOKEN_URL, {"email": self.user.email, "password": self.password}
        )

        response = self.client.post(
            TOKEN_VERIFY_URL, {"token": token_response.data["access"]}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_verify_token_with_invalid_token_fails(self):
        response = self.client.post(TOKEN_VERIFY_URL, {"token": "invalid-token"})

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
