from django.test import TestCase
from django.urls import reverse

from myapp.tests.helpers import PWD, make_coach, make_player
from users.forms import RegistrationForm
from users.models import User

DATA = {"username": "ivan", "first_name": "Иван", "last_name": "Иванов", "email": "ivan@example.com",
        "password1": "Str0ng!Pass_77", "password2": "Str0ng!Pass_77", "role": "player"}


class RegistrationTest(TestCase):
    def test_player_registers_approved_and_logged_in(self):
        resp = self.client.post(reverse("register"), DATA)
        user = User.objects.get(username="ivan")
        self.assertEqual((user.role, user.is_approved), ("player", True))
        self.assertRedirects(resp, reverse("profile"), fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)

    def test_coach_waits_for_approval(self):
        resp = self.client.post(reverse("register"), {**DATA, "role": "coach"})
        self.assertRedirects(resp, reverse("coach_pending"))
        self.assertFalse(User.objects.get(username="ivan").is_approved)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_unapproved_coach_cannot_login(self):
        self.client.post(reverse("register"), {**DATA, "role": "coach"})
        resp = self.client.post(reverse("login"), {"username": "ivan", "password": "Str0ng!Pass_77"})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_approved_coach_can_login(self):
        self.client.post(reverse("register"), {**DATA, "role": "coach"})
        User.objects.filter(username="ivan").update(is_approved=True)
        resp = self.client.post(reverse("login"), {"username": "ivan", "password": "Str0ng!Pass_77"})
        self.assertRedirects(resp, reverse("profile"), fetch_redirect_response=False)

    def test_invalid_role_and_password_mismatch(self):
        self.assertFalse(RegistrationForm({**DATA, "role": "admin"}).is_valid())
        self.assertFalse(RegistrationForm({**DATA, "password2": "other"}).is_valid())

    def test_email_required(self):
        self.assertFalse(RegistrationForm({**DATA, "email": ""}).is_valid())


class ProfileTest(TestCase):
    def setUp(self):
        self.player = make_player()
        self.coach = make_coach()

    def test_profile_redirects_by_role(self):
        self.client.login(username="player", password=PWD)
        self.assertRedirects(self.client.get(reverse("profile")), reverse("player_dashboard"))
        self.client.login(username="coach", password=PWD)
        self.assertRedirects(self.client.get(reverse("profile")), reverse("coach_dashboard"))

    def test_profile_requires_login(self):
        resp = self.client.get(reverse("profile_edit"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp.url)

    def test_profile_edit(self):
        self.client.login(username="player", password=PWD)
        resp = self.client.post(reverse("profile_edit"), {"first_name": "Пётр", "last_name": "Петров", "email": "new@example.com"})
        self.assertRedirects(resp, reverse("profile_edit"))
        self.player.refresh_from_db()
        self.assertEqual((self.player.first_name, self.player.email), ("Пётр", "new@example.com"))

    def test_profile_email_must_be_unique(self):
        self.client.login(username="player", password=PWD)
        resp = self.client.post(reverse("profile_edit"), {"first_name": "A", "last_name": "B", "email": "coach@example.com"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors["email"])

    def test_password_change(self):
        self.client.login(username="player", password=PWD)
        resp = self.client.post(reverse("password_change"), {
            "old_password": PWD, "new_password1": "Another!Pass_99", "new_password2": "Another!Pass_99"})
        self.assertRedirects(resp, reverse("profile_edit"))
        self.player.refresh_from_db()
        self.assertTrue(self.player.check_password("Another!Pass_99"))

    def test_logout(self):
        self.client.login(username="player", password=PWD)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)
