from django.urls import path

from . import player_views

urlpatterns = [
    path("cabinet/", player_views.player_dashboard, name="player_dashboard"),
    path("schedule/", player_views.player_schedule, name="player_schedule"),
    path("results/", player_views.player_results, name="player_results"),
]
