from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class CoachRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Доступ только подтверждённому тренеру."""

    def test_func(self):
        user = self.request.user
        return user.is_coach and user.is_approved


class CoachFormMixin:
    """Передаёт текущего тренера в форму."""

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["coach"] = self.request.user
        return kwargs
