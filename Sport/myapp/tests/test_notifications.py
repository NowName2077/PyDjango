from django.core import mail
from django.core.management import call_command
from django.test import TestCase

from myapp.notifications import send_event_reminders

from .helpers import make_coach, make_match, make_player, make_team, make_training


class ReminderTest(TestCase):
    def setUp(self):
        self.coach = make_coach()
        self.p1 = make_player("p1")
        self.p2 = make_player("p2")
        self.team = make_team(self.coach, players=[self.p1, self.p2])

    def test_match_reminder_sent_to_players(self):
        make_match(self.team, hours=10)
        self.assertEqual(send_event_reminders(), 1)
        self.assertCountEqual(mail.outbox[0].to, ["p1@example.com", "p2@example.com"])
        self.assertIn("Волки", mail.outbox[0].subject)

    def test_training_reminder_sent(self):
        make_training(self.team, hours=5, content="Силовая")
        self.assertEqual(send_event_reminders(), 1)
        self.assertIn("Силовая", mail.outbox[0].body)

    def test_not_sent_twice(self):
        make_match(self.team, hours=10)
        send_event_reminders()
        self.assertEqual(send_event_reminders(), 0)
        self.assertEqual(len(mail.outbox), 1)

    def test_far_and_past_events_ignored(self):
        make_match(self.team, hours=100)
        make_match(self.team, hours=-5)
        make_training(self.team, hours=72)
        self.assertEqual(send_event_reminders(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_custom_window(self):
        make_match(self.team, hours=100)
        self.assertEqual(send_event_reminders(hours=120), 1)

    def test_inactive_player_skipped(self):
        self.p2.is_active = False
        self.p2.save()
        make_match(self.team, hours=10)
        send_event_reminders()
        self.assertEqual(mail.outbox[0].to, ["p1@example.com"])

    def test_team_without_players_marks_but_no_mail(self):
        match = make_match(make_team(self.coach, name="Пустая"), hours=3)
        self.assertEqual(send_event_reminders(), 0)
        match.refresh_from_db()
        self.assertTrue(match.reminder_sent)

    def test_management_command(self):
        make_match(self.team, hours=2)
        call_command("send_reminders")
        self.assertEqual(len(mail.outbox), 1)
