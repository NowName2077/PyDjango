import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F
from django.utils import timezone


class Team(models.Model):
    name = models.CharField("Название", max_length=100)
    sport = models.CharField("Вид спорта", max_length=50)
    coach = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="coached_teams",
        limit_choices_to={"role": "coach"},
        verbose_name="Тренер",
    )
    players = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="teams",
        limit_choices_to={"role": "player"},
        blank=True,
        verbose_name="Игроки",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Команда"
        verbose_name_plural = "Команды"
        constraints = [
            models.UniqueConstraint(fields=["coach", "name"], name="unique_team_name_per_coach"),
        ]

    def __str__(self):
        return f"{self.name} ({self.sport})"


class MatchQuerySet(models.QuerySet):
    def by_result(self, result):
        if result == "win":
            return self.filter(team_score__gt=F("opponent_score"))
        if result == "draw":
            return self.filter(team_score=F("opponent_score"))
        if result == "loss":
            return self.filter(team_score__lt=F("opponent_score"))
        if result == "pending":
            return self.filter(team_score__isnull=True)
        return self


class Match(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="matches", verbose_name="Команда")
    opponent = models.CharField("Соперник", max_length=100)
    date = models.DateTimeField("Дата и время")
    location = models.CharField("Место проведения", max_length=200)
    team_score = models.PositiveIntegerField("Наш счёт", null=True, blank=True)
    opponent_score = models.PositiveIntegerField("Счёт соперника", null=True, blank=True)
    reminder_sent = models.BooleanField("Напоминание отправлено", default=False, editable=False)

    objects = MatchQuerySet.as_manager()

    class Meta:
        verbose_name = "Матч"
        verbose_name_plural = "Матчи"
        ordering = ["-date"]

    @property
    def result(self):
        if self.team_score is None or self.opponent_score is None:
            return "Не сыгран"
        if self.team_score > self.opponent_score:
            return "Победа"
        if self.team_score < self.opponent_score:
            return "Поражение"
        return "Ничья"

    def __str__(self):
        return f"{self.team.name} vs {self.opponent} ({self.date:%d.%m.%Y})"


class TrainingSession(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="trainings", verbose_name="Команда")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="planned_trainings",
        limit_choices_to={"role": "coach"},
        verbose_name="Тренер",
    )
    date = models.DateField("Дата")
    start_time = models.TimeField("Время начала")
    end_time = models.TimeField("Время окончания", null=True, blank=True)
    content = models.TextField("Содержание тренировки")
    reminder_sent = models.BooleanField("Напоминание отправлено", default=False, editable=False)

    class Meta:
        verbose_name = "Тренировка"
        verbose_name_plural = "Тренировки"
        ordering = ["date", "start_time"]

    @property
    def starts_at(self):
        return timezone.make_aware(
            datetime.datetime.combine(self.date, self.start_time),
            timezone.get_current_timezone(),
        )

    def clean(self):
        if self.end_time and self.end_time <= self.start_time:
            raise ValidationError("Время окончания должно быть позже начала.")

    def __str__(self):
        return f"{self.team.name}: {self.date:%d.%m.%Y} {self.start_time:%H:%M}"

class Feedback(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="feedbacks", verbose_name="Автор",
    )
    team = models.ForeignKey(
        Team, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="feedbacks", verbose_name="Команда",
    )
    text = models.TextField("Отзыв")
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Отзыв от {self.user.username} ({self.created_at:%d.%m.%Y})"