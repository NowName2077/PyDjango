import datetime

from django.utils import timezone

from myapp.models import Match, Team, TrainingSession
from users.models import User

PWD = "pass12345!X"


def make_user(username, role, approved=True):
    return User.objects.create_user(
        username, f"{username}@example.com", PWD,
        first_name=username.capitalize(), last_name="Тестов", role=role, is_approved=approved,
    )


def make_coach(username="coach"):
    return make_user(username, User.Role.COACH)


def make_player(username="player"):
    return make_user(username, User.Role.PLAYER)


def make_team(coach, name="Орлы", sport="Футбол", players=()):
    team = Team.objects.create(name=name, sport=sport, coach=coach)
    team.players.set(players)
    return team


def make_match(team, hours=48, **kw):
    kw.setdefault("opponent", "Волки")
    kw.setdefault("location", "Стадион")
    return Match.objects.create(team=team, date=timezone.now() + datetime.timedelta(hours=hours), **kw)


def make_training(team, hours=5, content="Разминка", **kw):
    when = timezone.localtime(timezone.now() + datetime.timedelta(hours=hours))
    return TrainingSession.objects.create(
        team=team, created_by=team.coach, date=when.date(),
        start_time=when.time().replace(microsecond=0), content=content, **kw,
    )
