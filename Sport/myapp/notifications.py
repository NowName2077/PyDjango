
import datetime

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import Match, TrainingSession


def _recipients(team):
    return [p.email for p in team.players.filter(is_active=True) if p.email]


def send_event_reminders(now=None, hours=None):

    now = now or timezone.now()
    hours = hours if hours is not None else settings.REMINDER_HOURS
    limit = now + datetime.timedelta(hours=hours)
    tz = timezone.get_current_timezone()
    sent = 0

    matches = Match.objects.filter(
        reminder_sent=False, date__gt=now, date__lte=limit
    ).select_related("team")
    for match in matches:
        to = _recipients(match.team)
        if to:
            send_mail(
                f"Напоминание о матче: {match.team.name} — {match.opponent}",
                f"Матч {match.date.astimezone(tz):%d.%m.%Y в %H:%M}, место: {match.location}.",
                settings.DEFAULT_FROM_EMAIL, to,
            )
            sent += 1
        match.reminder_sent = True
        match.save(update_fields=["reminder_sent"])

    trainings = TrainingSession.objects.filter(
        reminder_sent=False,
        date__gte=now.astimezone(tz).date(),
        date__lte=limit.astimezone(tz).date(),
    ).select_related("team")
    for training in trainings:
        if not (now < training.starts_at <= limit):
            continue
        to = _recipients(training.team)
        if to:
            send_mail(
                f"Напоминание о тренировке: {training.team.name}",
                f"Тренировка {training.date:%d.%m.%Y в %H:%M}.\n\n{training.content}",
                settings.DEFAULT_FROM_EMAIL, to,
            )
            sent += 1
        training.reminder_sent = True
        training.save(update_fields=["reminder_sent"])
    return sent
