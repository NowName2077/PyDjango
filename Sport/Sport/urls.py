from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("coach/", include("myapp.urls")),
    path("player/", include("myapp.player_urls")),
    path("", RedirectView.as_view(pattern_name="profile"), name="home"),
]
