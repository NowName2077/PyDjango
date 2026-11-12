from django import forms
from django.contrib.auth import get_user_model

from .models import Match, Team, TrainingSession

User = get_user_model()


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ("name", "sport", "players")
        widgets = {"players": forms.CheckboxSelectMultiple}

    def __init__(self, *args, coach, **kwargs):
        super().__init__(*args, **kwargs)
        self.coach = coach
        self.fields["players"].queryset = User.objects.filter(
            role=User.Role.PLAYER, is_active=True
        )

    def clean(self):
        cleaned = super().clean()
        name = cleaned.get("name")
        # coach не входит в поля формы, поэтому уникальность проверяем вручную
        if name and Team.objects.filter(coach=self.coach, name=name).exclude(
            pk=self.instance.pk
        ).exists():
            self.add_error("name", "У вас уже есть команда с таким названием.")
        return cleaned


class MatchForm(forms.ModelForm):
    class Meta:
        model = Match
        fields = ("team", "opponent", "date", "location", "team_score", "opponent_score")
        widgets = {
            "date": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
        }

    def __init__(self, *args, coach, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["team"].queryset = Team.objects.filter(coach=coach)
        self.fields["date"].input_formats = ["%Y-%m-%dT%H:%M"]

    def clean(self):
        cleaned = super().clean()
        ours, theirs = cleaned.get("team_score"), cleaned.get("opponent_score")
        if (ours is None) != (theirs is None):
            raise forms.ValidationError("Укажите оба счёта или оставьте оба пустыми.")
        return cleaned


class TrainingForm(forms.ModelForm):
    class Meta:
        model = TrainingSession
        fields = ("team", "date", "start_time", "end_time", "content")
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "end_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "content": forms.Textarea(attrs={"rows": 5}),
        }

    def __init__(self, *args, coach, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["team"].queryset = Team.objects.filter(coach=coach)
