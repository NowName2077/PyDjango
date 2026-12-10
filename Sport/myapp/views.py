from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.messages.views import SuccessMessageMixin
from django.core.mail import send_mail
from django.db.models import Count
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, UpdateView,
)

from users.decorators import coach_required

from .filters import MatchFilterForm
from .forms import FeedbackForm, MatchForm, TeamForm, TrainingForm
from .mixins import CoachFormMixin, CoachRequiredMixin
from .models import Match, Team, TrainingSession

# ---------- Кабинет ----------

@coach_required
def coach_dashboard(request):
    user = request.user
    now = timezone.now()
    today = timezone.localdate()

    context = {
        "teams_count": Team.objects.filter(coach=user).count(),
        "upcoming_trainings": TrainingSession.objects.filter(
            team__coach=user, date__gte=today
        ).select_related("team")[:5],
        "upcoming_matches": Match.objects.filter(team__coach=user, date__gte=now)
        .select_related("team")
        .order_by("date")[:5],
        "recent_matches": Match.objects.filter(
            team__coach=user, date__lt=now, team_score__isnull=False
        ).select_related("team")[:5],
    }
    return render(request, "teams/dashboard.html", context)


# ---------- Команды ----------

class TeamListView(CoachRequiredMixin, ListView):
    template_name = "teams/team_list.html"
    context_object_name = "teams"

    def get_queryset(self):
        return Team.objects.filter(coach=self.request.user).annotate(
            players_count=Count("players")
        )


class TeamDetailView(CoachRequiredMixin, DetailView):
    template_name = "teams/team_detail.html"
    context_object_name = "team"

    def get_queryset(self):
        return Team.objects.filter(coach=self.request.user)


class TeamCreateView(CoachRequiredMixin, CoachFormMixin, SuccessMessageMixin, CreateView):
    form_class = TeamForm
    template_name = "teams/form.html"
    success_url = reverse_lazy("team_list")
    success_message = "Команда «%(name)s» создана."
    extra_context = {"title": "Новая команда"}

    def form_valid(self, form):
        form.instance.coach = self.request.user
        return super().form_valid(form)


class TeamUpdateView(CoachRequiredMixin, CoachFormMixin, SuccessMessageMixin, UpdateView):
    form_class = TeamForm
    template_name = "teams/form.html"
    success_url = reverse_lazy("team_list")
    success_message = "Команда «%(name)s» сохранена."
    extra_context = {"title": "Редактирование команды"}

    def get_queryset(self):
        return Team.objects.filter(coach=self.request.user)


class TeamDeleteView(CoachRequiredMixin, DeleteView):
    template_name = "teams/confirm_delete.html"
    success_url = reverse_lazy("team_list")

    def get_queryset(self):
        return Team.objects.filter(coach=self.request.user)


# ---------- Матчи ----------

class MatchListView(CoachRequiredMixin, ListView):
    template_name = "teams/match_list.html"
    context_object_name = "matches"

    def get_filter_form(self):
        return MatchFilterForm(
            self.request.GET or None,
            teams=Team.objects.filter(coach=self.request.user),
        )

    def get_queryset(self):
        qs = Match.objects.filter(team__coach=self.request.user).select_related("team")
        return self.get_filter_form().filter(qs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        results = [m.result for m in ctx["matches"]]
        ctx.update(
            filter_form=self.get_filter_form(),
            wins=results.count("Победа"),
            draws=results.count("Ничья"),
            losses=results.count("Поражение"),
        )
        return ctx


class MatchCreateView(CoachRequiredMixin, CoachFormMixin, SuccessMessageMixin, CreateView):
    form_class = MatchForm
    template_name = "teams/form.html"
    success_url = reverse_lazy("match_list")
    success_message = "Матч добавлен."
    extra_context = {"title": "Новый матч"}


class MatchUpdateView(CoachRequiredMixin, CoachFormMixin, SuccessMessageMixin, UpdateView):
    form_class = MatchForm
    template_name = "teams/form.html"
    success_url = reverse_lazy("match_list")
    success_message = "Матч сохранён."
    extra_context = {"title": "Редактирование матча / внесение результата"}

    def get_queryset(self):
        return Match.objects.filter(team__coach=self.request.user)


class MatchDeleteView(CoachRequiredMixin, DeleteView):
    template_name = "teams/confirm_delete.html"
    success_url = reverse_lazy("match_list")

    def get_queryset(self):
        return Match.objects.filter(team__coach=self.request.user)


# ---------- Тренировки ----------

class TrainingListView(CoachRequiredMixin, ListView):
    template_name = "teams/training_list.html"
    context_object_name = "trainings"

    def get_queryset(self):
        return TrainingSession.objects.filter(
            team__coach=self.request.user
        ).select_related("team")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = timezone.localdate()
        ctx["upcoming"] = [t for t in ctx["trainings"] if t.date >= today]
        ctx["past"] = [t for t in ctx["trainings"] if t.date < today][::-1]
        return ctx


class TrainingCreateView(CoachRequiredMixin, CoachFormMixin, SuccessMessageMixin, CreateView):
    form_class = TrainingForm
    template_name = "teams/form.html"
    success_url = reverse_lazy("training_list")
    success_message = "Тренировка запланирована."
    extra_context = {"title": "Новая тренировка"}

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class TrainingUpdateView(CoachRequiredMixin, CoachFormMixin, SuccessMessageMixin, UpdateView):
    form_class = TrainingForm
    template_name = "teams/form.html"
    success_url = reverse_lazy("training_list")
    success_message = "Тренировка сохранена."
    extra_context = {"title": "Редактирование тренировки"}

    def get_queryset(self):
        return TrainingSession.objects.filter(team__coach=self.request.user)


class TrainingDeleteView(CoachRequiredMixin, DeleteView):
    template_name = "teams/confirm_delete.html"
    success_url = reverse_lazy("training_list")

    def get_queryset(self):
        return TrainingSession.objects.filter(team__coach=self.request.user)


# ---------- Обратная связь (тренеры и игроки) ----------

@login_required
def feedback(request):
    if request.method == "POST":
        form = FeedbackForm(request.POST, user=request.user)
        if form.is_valid():
            item = form.save(commit=False)
            item.user = request.user
            item.save()
            send_mail(
                f"Новый отзыв от {request.user.username}",
                item.text,
                settings.DEFAULT_FROM_EMAIL,
                [settings.FEEDBACK_RECIPIENT],
            )
            messages.success(request, "Спасибо за отзыв!")
            return redirect("feedback")
    else:
        form = FeedbackForm(user=request.user)
    return render(request, "teams/feedback.html", {"form": form})
