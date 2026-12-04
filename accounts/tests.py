from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .validators import validate_avatar


class AvatarValidatorTests(TestCase):
    def test_rejects_bad_extension(self):
        with self.assertRaises(ValidationError):
            validate_avatar(SimpleUploadedFile("avatar.txt", b"hello"))

    def test_rejects_large_file(self):
        big = SimpleUploadedFile("avatar.png", b"0" * (3 * 1024 * 1024))
        with self.assertRaises(ValidationError):
            validate_avatar(big)

    def test_accepts_small_png_name(self):
        validate_avatar(SimpleUploadedFile("avatar.png", b"0" * 1024))


class AuthFlowTests(TestCase):
    def test_signup_creates_user_and_profile(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "username": "newuser",
                "email": "new@example.com",
                "password1": "Str0ng-Pass!word",
                "password2": "Str0ng-Pass!word",
            },
        )
        self.assertEqual(response.status_code, 302)
        from django.contrib.auth import get_user_model

        user = get_user_model().objects.get(username="newuser")
        self.assertTrue(hasattr(user, "profile"))

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])
