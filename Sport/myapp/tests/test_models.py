from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from myapp.models import Match, TrainingSession

from .helpers import make_coach, make_match, make_player, make_team, make_training


class ModelsTest(TestCase):
    def setUp(self):
        self.coach = make_coach()
        self.player = make_player()
        self.team = make_team(self.coach, players=[self.player])

    def test_team_str(self):
        self.assertEqual(str(self.team), "Орлы (Футбол)")

    def test_unique_team_name_per_coach(self):
        with self.assertRaises(IntegrityError):
            make_team(self.coach, name="Орлы")

    def test_other_coach_can_reuse_name(self):
        make_team(make_coach("coach2"), name="Орлы")

    def test_match_result_property(self):
        cases = [(None, None, "Не сыгран"), (3, 1, "Победа"), (0, 2, "Поражение"), (1, 1, "Ничья")]
        for ours, theirs, expected in cases:
            m = make_match(self.team, team_score=ours, opponent_score=theirs)
            self.assertEqual(m.result, expected)

    def test_by_result_queryset(self):
        make_match(self.team, team_score=3, opponent_score=1)
        make_match(self.team, team_score=1, opponent_score=1)
        make_match(self.team, team_score=0, opponent_score=4)
        make_match(self.team)
        self.assertEqual(Match.objects.by_result("win").count(), 1)
        self.assertEqual(Match.objects.by_result("draw").count(), 1)
        self.assertEqual(Match.objects.by_result("loss").count(), 1)
        self.assertEqual(Match.objects.by_result("pending").count(), 1)
        self.assertEqual(Match.objects.by_result("").count(), 4)

    def test_training_end_must_follow_start(self):
        t = make_training(self.team)
        t.end_time = t.start_time
        with self.assertRaises(ValidationError):
            t.clean()

    def test_training_starts_at_is_aware(self):
        self.assertIsNotNone(make_training(self.team).starts_at.tzinfo)
