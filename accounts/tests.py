from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AuthTests(TestCase):
    def test_register_logs_user_in(self):
        r = self.client.post(reverse("accounts:register"), {
            "username": "newuser", "email": "new@example.com",
            "password1": "Str0ng-pass-123", "password2": "Str0ng-pass-123",
        })
        self.assertRedirects(r, reverse("store:home"))
        self.assertTrue(User.objects.filter(username="newuser").exists())
        self.assertIn("_auth_user_id", self.client.session)

    def test_duplicate_email_rejected(self):
        User.objects.create_user("a", "dup@example.com", "pass12345!")
        r = self.client.post(reverse("accounts:register"), {
            "username": "b", "email": "dup@example.com",
            "password1": "Str0ng-pass-123", "password2": "Str0ng-pass-123",
        })
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="b").exists())

    def test_login_and_logout(self):
        User.objects.create_user("rifat", "r@example.com", "pass12345!")
        r = self.client.post(reverse("accounts:login"), {"username": "rifat", "password": "pass12345!"})
        self.assertRedirects(r, reverse("store:home"))
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_bad_password(self):
        User.objects.create_user("rifat", "r@example.com", "pass12345!")
        r = self.client.post(reverse("accounts:login"), {"username": "rifat", "password": "wrong"})
        self.assertEqual(r.status_code, 200)
