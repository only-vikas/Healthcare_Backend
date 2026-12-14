"""Tests for authentication APIs and health check endpoint."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthenticationAPITests(APITestCase):
    """Integration tests for user registration, JWT login, and profile endpoints."""

    def setUp(self):
        self.register_url = reverse("auth-register")
        self.login_url = reverse("auth-login")
        self.profile_url = reverse("auth-profile")
        self.refresh_url = reverse("auth-token-refresh")
        self.health_url = reverse("health-check")

    def test_health_check(self):
        response = self.client.get(self.health_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "ok")
        self.assertEqual(response.data["database"], "connected")

    def test_register_success_normalizes_email_and_returns_tokens(self):
        payload = {
            "name": "  Alice Johnson  ",
            "email": "Alice.Johnson@Example.COM",
            "password": "StrongPassword!123",
        }
        response = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["name"], "Alice Johnson")
        self.assertEqual(response.data["user"]["email"], "alice.johnson@example.com")
        self.assertIn("access", response.data["tokens"])
        self.assertIn("refresh", response.data["tokens"])
        self.assertTrue(User.objects.filter(email="alice.johnson@example.com").exists())

    def test_register_rejects_duplicate_email_case_insensitive(self):
        User.objects.create_user(
            email="bob@example.com",
            name="Bob Existing",
            password="StrongPassword!123",
        )
        response = self.client.post(
            self.register_url,
            {
                "name": "Bob Duplicate",
                "email": "BOB@EXAMPLE.COM",
                "password": "AnotherPassword!123",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_register_rejects_weak_password_and_blank_name(self):
        response = self.client.post(
            self.register_url,
            {"name": "   ", "email": "weak@example.com", "password": "123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertIn("details", response.data["error"])

    def test_login_success_and_protected_profile(self):
        User.objects.create_user(
            email="carol@example.com",
            name="Carol White",
            password="StrongPassword!123",
        )
        login_res = self.client.post(
            self.login_url,
            {"email": "Carol@Example.com", "password": "StrongPassword!123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_res.data)
        self.assertIn("refresh", login_res.data)
        self.assertEqual(login_res.data["user"]["email"], "carol@example.com")

        # Unauthenticated profile request must fail
        unauth_res = self.client.get(self.profile_url)
        self.assertEqual(unauth_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Authenticated profile request must succeed
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}")
        me_res = self.client.get(self.profile_url)
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["email"], "carol@example.com")

        # Refresh token works
        refresh_res = self.client.post(
            self.refresh_url,
            {"refresh": login_res.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)

    def test_login_invalid_credentials_returns_401(self):
        User.objects.create_user(
            email="dave@example.com",
            name="Dave Miller",
            password="StrongPassword!123",
        )
        response = self.client.post(
            self.login_url,
            {"email": "dave@example.com", "password": "WrongPassword!123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["error"]["code"], "authentication_failed")
