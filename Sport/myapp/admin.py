from django.contrib import admin
from django.db.models import Count

from .models import Match, Team, TrainingSession


from django.contrib import admin
from django.db.models import Count

from .models import Feedback, Match, Team, TrainingSession


class MatchResultFilter(admin.SimpleListFilter):
    title = "результат"
    parameter_name = "result"

    def lookups(self, request, model_admin):
        return [
            ("win", "Победа"),
            ("draw", "Ничья"),
            ("loss", "Поражение"),
            ("pending", "Не сыгран"),
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.by_result(self.value())
        return queryset

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "sport", "coach", "players_count", "created_at")
    list_filter = ("sport", "coach")
    search_fields = ("name", "sport", "coach__username", "coach__last_name")
    filter_horizontal = ("players",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_players=Count("players"))

    @admin.display(description="Игроков", ordering="_players")
    def players_count(self, obj):
        return obj._players

@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ("team", "opponent", "date", "location", "result", "score")
    list_filter = ("team", "date", MatchResultFilter)
    search_fields = ("opponent", "location", "team__name")
    date_hierarchy = "date"
    list_select_related = ("team",)

    @admin.display(description="Счёт")
    def score(self, obj):
        if obj.team_score is None:
            return "—"
        return f"{obj.team_score}:{obj.opponent_score}"

    @admin.display(description="Результат")
    def result(self, obj):
        return obj.result

@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = ("team", "date", "start_time", "end_time", "created_by")
    list_filter = ("team", "date")
    search_fields = ("team__name", "content")
    date_hierarchy = "date"
    list_select_related = ("team", "created_by")


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("user", "team", "created_at")
    list_filter = ("team",)