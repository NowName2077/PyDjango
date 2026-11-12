from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        COACH = "coach", "Тренер"
        PLAYER = "player", "Игрок"

    role = models.CharField(
        "Роль",
        max_length=10,
        choices=Role.choices,
        default=Role.PLAYER,
    )
    is_approved = models.BooleanField("Подтверждён администратором", default=True)

    @property
    def is_coach(self):
        return self.role == self.Role.COACH

    @property
    def is_player(self):
        return self.role == self.Role.PLAYER

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
