from django.urls import path

from . import views

urlpatterns = [
    path("cabinet/", views.coach_dashboard, name="coach_dashboard"),

    path("myapp/", views.TeamListView.as_view(), name="team_list"),
    path("myapp/add/", views.TeamCreateView.as_view(), name="team_create"),
    path("myapp/<int:pk>/", views.TeamDetailView.as_view(), name="team_detail"),
    path("myapp/<int:pk>/edit/", views.TeamUpdateView.as_view(), name="team_update"),
    path("myapp/<int:pk>/delete/", views.TeamDeleteView.as_view(), name="team_delete"),

    path("matches/", views.MatchListView.as_view(), name="match_list"),
    path("matches/add/", views.MatchCreateView.as_view(), name="match_create"),
    path("matches/<int:pk>/edit/", views.MatchUpdateView.as_view(), name="match_update"),
    path("matches/<int:pk>/delete/", views.MatchDeleteView.as_view(), name="match_delete"),

    path("trainings/", views.TrainingListView.as_view(), name="training_list"),
    path("trainings/add/", views.TrainingCreateView.as_view(), name="training_create"),
    path("trainings/<int:pk>/edit/", views.TrainingUpdateView.as_view(), name="training_update"),
    path("trainings/<int:pk>/delete/", views.TrainingDeleteView.as_view(), name="training_delete"),
]
