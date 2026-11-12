from datetime import datetime

from django.shortcuts import render
from django.utils import timezone

from users.decorators import player_required

from .filters import MatchFilterForm
from .models import Match, Team, TrainingSession


def _upcoming_events(user, team_id=None):
    """Единое расписание: будущие тренировки и матчи игрока по времени."""
    now = timezone.now()
    today = timezone.localdate()

    trainings = TrainingSession.objects.filter(
        team__players=user, date__gte=today
    ).select_related("team")
    matches = Match.objects.filter(team__players=user, date__gte=now).select_related("team")

    if team_id:
        trainings = trainings.filter(team_id=team_id)
        matches = matches.filter(team_id=team_id)

    events = []
    for t in trainings:
        when = timezone.make_aware(datetime.combine(t.date, t.start_time))
        if when >= now:
            events.append({
                "kind": "training",
                "when": when,
                "team": t.team,
                "title": "Тренировка",
                "details": t.content,
                "end_time": t.end_time,
            })
    for m in matches:
        events.append({
            "kind": "match",
            "when": m.date,
            "team": m.team,
            "title": f"Матч против {m.opponent}",
            "details": m.location,
            "end_time": None,
        })

    events.sort(key=lambda e: e["when"])
    return events


def _team_id_from_request(request, teams):
    team_id = request.GET.get("team", "")
    if team_id.isdigit() and teams.filter(pk=team_id).exists():
        return int(team_id)
    return None


@player_required
def player_dashboard(request):
    user = request.user
    context = {
        "teams": Team.objects.filter(players=user).select_related("coach"),
        "events": _upcoming_events(user)[:5],
        "recent_matches": Match.objects.filter(
            team__players=user, team_score__isnull=False
        ).select_related("team")[:5],
    }
    return render(request, "teams/player_dashboard.html", context)


@player_required
def player_schedule(request):
    teams = Team.objects.filter(players=request.user)
    team_id = _team_id_from_request(request, teams)
    context = {
        "teams": teams,
        "selected_team": team_id,
        "events": _upcoming_events(request.user, team_id),
    }
    return render(request, "teams/player_schedule.html", context)


@player_required
def player_results(request):
    teams = Team.objects.filter(players=request.user)
    form = MatchFilterForm(request.GET or None, teams=teams, allow_pending=False)

    base_qs = Match.objects.filter(
        team__players=request.user, team_score__isnull=False
    ).select_related("team")
    matches = list(form.filter(base_qs))

    results = [m.result for m in matches]
    context = {
        "filter_form": form,
        "matches": matches,
        "wins": results.count("Победа"),
        "draws": results.count("Ничья"),
        "losses": results.count("Поражение"),
    }
    return render(request, "teams/player_results.html", context)
