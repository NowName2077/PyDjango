from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import UpdateView

from .forms import ProfileForm, RegistrationForm, UserLoginForm


def register(request):
    if request.user.is_authenticated:
        return redirect("profile")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            if user.is_approved:
                login(request, user)
                return redirect("profile")
            # тренер: вход закрыт до подтверждения администратором
            return redirect("coach_pending")
    else:
        form = RegistrationForm()
    return render(request, "users/register.html", {"form": form})


def coach_pending(request):
    return render(request, "users/coach_pending.html")


class UserLoginView(LoginView):
    template_name = "users/login.html"
    authentication_form = UserLoginForm
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    next_page = "login"


@login_required
def profile(request):
    """Перенаправляет в кабинет в зависимости от роли."""
    if request.user.is_coach:
        return redirect("coach_dashboard")
    return redirect("player_dashboard")


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/profile_edit.html"
    success_url = reverse_lazy("profile_edit")
    success_message = "Профиль обновлён."

    def get_object(self, queryset=None):
        return self.request.user


class UserPasswordChangeView(SuccessMessageMixin, PasswordChangeView):
    template_name = "users/password_change.html"
    success_url = reverse_lazy("profile_edit")
    success_message = "Пароль изменён."
