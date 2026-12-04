
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User


class TrustVaultAuthenticationTests(TestCase):

    def setUp(self):
        self.username = "testuser"
        self.password = "TrustVault#2026"
        self.email = "testuser@example.com"

    def test_registration_creates_account_and_logs_user_in(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": self.username,
                "email": self.email,
                "password1": self.password,
                "password2": self.password,
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(
            User.objects.filter(username=self.username).exists()
        )
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            username="existinguser",
            email=self.email,
            password=self.password,
        )

        response = self.client.post(
            reverse("register"),
            {
                "username": "anotheruser",
                "email": self.email,
                "password1": self.password,
                "password2": self.password,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            User.objects.filter(username="anotheruser").exists()
        )

    def test_valid_login(self):
        User.objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password,
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": self.username,
                "password": self.password,
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_invalid_login_is_rejected(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": self.username,
                "password": "WrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("dashboard"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('dashboard')}",
            fetch_redirect_response=False,
        )

    def test_logout_requires_post_and_preserves_session_on_get(self):
        user = User.objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password,
        )
        self.client.force_login(user)

        response = self.client.get(reverse("logout"))

        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(
            User.objects.filter(username=self.username).exists()
        )
        self.assertIn("_auth_user_id", self.client.session)

    def test_post_logout_ends_session(self):
        user = User.objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password,
        )
        self.client.force_login(user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)
