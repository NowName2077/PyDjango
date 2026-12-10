from django.core.management.base import BaseCommand

from myapp.notifications import send_event_reminders


class Command(BaseCommand):
    help = "Отправляет игрокам email-напоминания о ближайших матчах и тренировках"

    def add_arguments(self, parser):
        parser.add_argument("--hours", type=int, default=None, help="За сколько часов напоминать")

    def handle(self, *args, **options):
        sent = send_event_reminders(hours=options["hours"])
        self.stdout.write(self.style.SUCCESS(f"Отправлено писем: {sent}"))
