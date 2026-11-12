from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class RegistrationForm(UserCreationForm):
    """Единая форма регистрации: роль выбирается прямо в форме."""

    ROLE_CHOICES = [
        (User.Role.PLAYER, "Игрок"),
        (User.Role.COACH, "Тренер (заявку подтверждает администратор)"),
    ]

    role = forms.ChoiceField(
        label="Я регистрируюсь как",
        choices=ROLE_CHOICES,
        widget=forms.RadioSelect,
        initial=User.Role.PLAYER,
    )
    email = forms.EmailField(label="Email", required=True)

    field_order = [
        "role", "username", "first_name", "last_name",
        "email", "password1", "password2",
    ]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.role = self.cleaned_data["role"]
        # игроки активны сразу, тренеры ждут подтверждения администратора
        user.is_approved = user.role == User.Role.PLAYER
        if commit:
            user.save()
        return user


class UserLoginForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_coach and not user.is_approved:
            raise forms.ValidationError(
                "Заявка тренера ещё не подтверждена администратором.",
                code="not_approved",
            )


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Этот email уже используется.")
        return email