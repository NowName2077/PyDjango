import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

from myapp.models import Match, Team, TrainingSession
from users.models import User


class Command(BaseCommand):
    help = "Создаёт демо-данные: тренер coach1, игроки player1..3 (пароль demo12345), команды, матчи, тренировки"

    def handle(self, *args, **options):
        pwd = "demo12345"
        coach, _ = User.objects.get_or_create(username="coach1", defaults=dict(
            first_name="Алексей", last_name="Тренеров", email="coach1@example.com",
            role=User.Role.COACH, is_approved=True))
        coach.set_password(pwd); coach.save()
        players = []
        for i, (fn, ln) in enumerate([("Иван", "Петров"), ("Пётр", "Сидоров"), ("Сергей", "Орлов")], 1):
            p, _ = User.objects.get_or_create(username=f"player{i}", defaults=dict(
                first_name=fn, last_name=ln, email=f"player{i}@example.com", role=User.Role.PLAYER))
            p.set_password(pwd); p.save()
            players.append(p)
        team, _ = Team.objects.get_or_create(coach=coach, name="Орлы", defaults={"sport": "Футбол"})
        team.players.set(players)
        now = timezone.now()
        d = datetime.timedelta
        for days, opp, ours, theirs in [(-14, "Волки", 3, 1), (-7, "Медведи", 1, 1), (-3, "Тигры", 0, 2),
                                         (2, "Динамо", None, None), (9, "Спартак", None, None)]:
            Match.objects.get_or_create(team=team, opponent=opp, defaults=dict(
                date=now + d(days=days), location="Центральный стадион", team_score=ours, opponent_score=theirs))
        for days in (1, 4, 8):
            day = timezone.localdate() + d(days=days)
            TrainingSession.objects.get_or_create(team=team, date=day, start_time=datetime.time(18, 30), defaults=dict(
                created_by=coach, end_time=datetime.time(20, 0), content="Разминка, отработка стандартов, двусторонка"))
        self.stdout.write(self.style.SUCCESS("Демо-данные созданы: coach1 / player1 (пароль demo12345)"))
