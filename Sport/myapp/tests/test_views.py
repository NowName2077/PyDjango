import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from myapp.models import Feedback, Match, Team, TrainingSession

from .helpers import PWD, make_coach, make_match, make_player, make_team, make_training, make_user


class BaseCase(TestCase):
    def setUp(self):
        self.coach = make_coach()
        self.coach2 = make_coach("coach2")
        self.player = make_player()
        self.outsider = make_player("outsider")
        self.team = make_team(self.coach, players=[self.player])

    def login(self, user):
        self.client.login(username=user.username, password=PWD)


class AccessTest(BaseCase):
    COACH_URLS = ["coach_dashboard", "team_list", "team_create", "match_list", "match_create",
                  "training_list", "training_create"]
    PLAYER_URLS = ["player_dashboard", "player_schedule", "player_results"]

    def test_anonymous_redirected_to_login(self):
        for name in self.COACH_URLS + self.PLAYER_URLS + ["feedback", "profile_edit"]:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302, name)
            self.assertIn(reverse("login"), resp.url, name)

    def test_player_forbidden_on_coach_pages(self):
        self.login(self.player)
        for name in self.COACH_URLS:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_coach_forbidden_on_player_pages(self):
        self.login(self.coach)
        for name in self.PLAYER_URLS:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_unapproved_coach_forbidden(self):
        make_user("newcoach", "coach", approved=False)
        self.login(make_user("pending", "coach", approved=False))
        self.assertEqual(self.client.get(reverse("team_list")).status_code, 403)

    def test_pages_render_for_roles(self):
        self.login(self.coach)
        for name in self.COACH_URLS:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.login(self.player)
        for name in self.PLAYER_URLS + ["feedback"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)


class TeamTest(BaseCase):
    def test_coach_creates_team(self):
        self.login(self.coach)
        resp = self.client.post(reverse("team_create"), {"name": "Соколы", "sport": "Хоккей", "players": [self.player.pk]})
        self.assertRedirects(resp, reverse("team_list"))
        team = Team.objects.get(name="Соколы")
        self.assertEqual(team.coach, self.coach)
        self.assertEqual(list(team.players.all()), [self.player])

    def test_duplicate_name_rejected_case_insensitive(self):
        self.login(self.coach)
        resp = self.client.post(reverse("team_create"), {"name": "орлы", "sport": "Футбол"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Team.objects.filter(coach=self.coach).count(), 1)

    def test_only_players_selectable(self):
        self.login(self.coach)
        resp = self.client.post(reverse("team_create"), {"name": "Z", "sport": "S", "players": [self.coach2.pk]})
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Team.objects.filter(name="Z").exists())

    def test_edit_and_delete_own_team(self):
        self.login(self.coach)
        resp = self.client.post(reverse("team_update", args=[self.team.pk]), {"name": "Орлы 2", "sport": "Футбол"})
        self.assertRedirects(resp, reverse("team_list"))
        self.team.refresh_from_db()
        self.assertEqual(self.team.name, "Орлы 2")
        self.client.post(reverse("team_delete", args=[self.team.pk]))
        self.assertFalse(Team.objects.exists())

    def test_cannot_touch_foreign_team(self):
        self.login(self.coach2)
        for name in ["team_detail", "team_update", "team_delete"]:
            self.assertEqual(self.client.get(reverse(name, args=[self.team.pk])).status_code, 404, name)


class TrainingTest(BaseCase):
    def data(self, **kw):
        return {"team": self.team.pk, "date": "2030-05-01", "start_time": "18:30", "end_time": "20:00",
                "content": "Кросс", **kw}

    def test_coach_plans_training(self):
        self.login(self.coach)
        resp = self.client.post(reverse("training_create"), self.data())
        self.assertRedirects(resp, reverse("training_list"))
        t = TrainingSession.objects.get()
        self.assertEqual((t.team, t.created_by, t.content), (self.team, self.coach, "Кросс"))

    def test_end_before_start_rejected(self):
        self.login(self.coach)
        resp = self.client.post(reverse("training_create"), self.data(end_time="17:00"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(TrainingSession.objects.count(), 0)

    def test_cannot_plan_for_foreign_team(self):
        self.login(self.coach2)
        resp = self.client.post(reverse("training_create"), self.data())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(TrainingSession.objects.count(), 0)

    def test_edit_delete(self):
        t = make_training(self.team)
        self.login(self.coach)
        resp = self.client.post(reverse("training_update", args=[t.pk]), self.data(content="Новое"))
        self.assertRedirects(resp, reverse("training_list"))
        t.refresh_from_db()
        self.assertEqual(t.content, "Новое")
        self.client.post(reverse("training_delete", args=[t.pk]))
        self.assertFalse(TrainingSession.objects.exists())

    def test_player_schedule_only_own_events(self):
        make_training(self.team, hours=30, content="Моя тренировка")
        make_training(make_team(self.coach2, name="Чужие"), hours=30, content="Чужая тренировка")
        make_match(self.team, hours=40, opponent="Свой соперник")
        self.login(self.player)
        resp = self.client.get(reverse("player_schedule"))
        self.assertContains(resp, "Моя тренировка")
        self.assertContains(resp, "Свой соперник")
        self.assertNotContains(resp, "Чужая тренировка")

    def test_schedule_team_filter(self):
        t2 = make_team(self.coach2, name="Вторая", players=[self.player])
        make_training(self.team, hours=30, content="Первая")
        make_training(t2, hours=30, content="Вторая тренировка")
        self.login(self.player)
        resp = self.client.get(reverse("player_schedule"), {"team": t2.pk})
        self.assertContains(resp, "Вторая тренировка")
        self.assertNotContains(resp, "Первая")


class MatchTest(BaseCase):
    def data(self, **kw):
        return {"team": self.team.pk, "opponent": "Волки", "date": "2030-06-01T15:00",
                "location": "Арена", "team_score": "", "opponent_score": "", **kw}

    def test_add_match_and_enter_result(self):
        self.login(self.coach)
        self.assertRedirects(self.client.post(reverse("match_create"), self.data()), reverse("match_list"))
        match = Match.objects.get()
        self.assertEqual(match.result, "Не сыгран")
        self.client.post(reverse("match_update", args=[match.pk]), self.data(team_score="3", opponent_score="1"))
        match.refresh_from_db()
        self.assertEqual((match.team_score, match.opponent_score, match.result), (3, 1, "Победа"))

    def test_single_score_rejected(self):
        self.login(self.coach)
        resp = self.client.post(reverse("match_create"), self.data(team_score="2"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Match.objects.count(), 0)

    def test_cannot_use_foreign_team_or_match(self):
        match = make_match(self.team)
        self.login(self.coach2)
        self.assertEqual(self.client.post(reverse("match_create"), self.data()).status_code, 200)
        self.assertEqual(Match.objects.count(), 1)
        self.assertEqual(self.client.get(reverse("match_update", args=[match.pk])).status_code, 404)

    def test_delete_match(self):
        match = make_match(self.team)
        self.login(self.coach)
        self.client.post(reverse("match_delete", args=[match.pk]))
        self.assertFalse(Match.objects.exists())

    def test_coach_filters(self):
        t2 = make_team(self.coach, name="Вторая")
        make_match(self.team, hours=-72, opponent="Альфа", team_score=2, opponent_score=0)
        make_match(self.team, hours=-24, opponent="Бета", team_score=0, opponent_score=1)
        make_match(t2, hours=24, opponent="Гамма")
        self.login(self.coach)
        url = reverse("match_list")
        self.assertEqual(self.client.get(url).context["matches"].count(), 3)
        self.assertEqual([m.opponent for m in self.client.get(url, {"result": "win"}).context["matches"]], ["Альфа"])
        self.assertEqual([m.opponent for m in self.client.get(url, {"team": t2.pk}).context["matches"]], ["Гамма"])
        self.assertEqual([m.opponent for m in self.client.get(url, {"result": "pending"}).context["matches"]], ["Гамма"])
        day = (timezone.now() - datetime.timedelta(hours=24)).astimezone(timezone.get_current_timezone()).date()
        by_date = self.client.get(url, {"date_from": day, "date_to": day}).context["matches"]
        self.assertEqual([m.opponent for m in by_date], ["Бета"])

    def test_filter_rejects_inverted_dates(self):
        make_match(self.team)
        self.login(self.coach)
        resp = self.client.get(reverse("match_list"), {"date_from": "2030-02-01", "date_to": "2030-01-01"})
        self.assertFalse(resp.context["filter_form"].is_valid())

    def test_match_list_stats(self):
        make_match(self.team, hours=-10, team_score=1, opponent_score=0)
        make_match(self.team, hours=-20, team_score=1, opponent_score=1)
        self.login(self.coach)
        ctx = self.client.get(reverse("match_list")).context
        self.assertEqual((ctx["wins"], ctx["draws"], ctx["losses"]), (1, 1, 0))

    def test_player_results_only_played_and_own(self):
        make_match(self.team, hours=-10, opponent="Сыгран", team_score=2, opponent_score=1)
        make_match(self.team, hours=30, opponent="Будущий")
        other = make_team(self.coach2, name="Чужие")
        make_match(other, hours=-10, opponent="Чужой", team_score=1, opponent_score=0)
        self.login(self.player)
        resp = self.client.get(reverse("player_results"))
        self.assertContains(resp, "Сыгран")
        self.assertNotContains(resp, "Будущий")
        self.assertNotContains(resp, "Чужой")

    def test_player_cannot_edit_match(self):
        match = make_match(self.team)
        self.login(self.player)
        self.assertEqual(self.client.get(reverse("match_update", args=[match.pk])).status_code, 403)


class FeedbackTest(BaseCase):
    def test_feedback_saved_and_emailed(self):
        from django.core import mail
        self.login(self.player)
        resp = self.client.post(reverse("feedback"), {"team": self.team.pk, "text": "Отличные тренировки"})
        self.assertRedirects(resp, reverse("feedback"))
        fb = Feedback.objects.get()
        self.assertEqual((fb.user, fb.team), (self.player, self.team))
        self.assertEqual(len(mail.outbox), 1)

    def test_coach_can_leave_feedback_without_team(self):
        self.login(self.coach)
        self.client.post(reverse("feedback"), {"text": "Хороший сайт"})
        self.assertEqual(Feedback.objects.get().team, None)

    def test_empty_text_rejected(self):
        self.login(self.player)
        self.assertEqual(self.client.post(reverse("feedback"), {"text": ""}).status_code, 200)
        self.assertEqual(Feedback.objects.count(), 0)

    def test_cannot_pick_foreign_team(self):
        self.login(self.outsider)
        resp = self.client.post(reverse("feedback"), {"team": self.team.pk, "text": "x"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Feedback.objects.count(), 0)
