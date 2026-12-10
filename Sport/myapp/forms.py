from django import forms
from django.contrib.auth import get_user_model

from .models import Feedback, Match, Team, TrainingSession

User = get_user_model()

class PlayerChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return obj.get_full_name() or obj.username

class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ("name", "sport", "players")
        widgets = {"players": forms.CheckboxSelectMultiple}

    def __init__(self, *args, coach, **kwargs):
        super().__init__(*args, **kwargs)
        self.coach = coach
        self.fields["players"] = PlayerChoiceField(
            queryset=User.objects.filter(role=User.Role.PLAYER, is_active=True).order_by("last_name", "username"),
            required=False, label="Игроки", widget=forms.CheckboxSelectMultiple,
        )

    def clean(self):
        cleaned = super().clean()
        name = cleaned.get("name")
        others = Team.objects.filter(coach=self.coach).exclude(pk=self.instance.pk)
        if name and any(t.name.casefold() == name.casefold() for t in others):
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
        self.fields["date"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%d.%m.%Y %H:%M"]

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

class FeedbackForm(forms.ModelForm):

    class Meta:
        model = Feedback
        fields = ("team", "text")
        widgets = {"text": forms.Textarea(attrs={"rows": 5})}
        labels = {"team": "Команда (необязательно)"}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        mine = Team.objects.filter(coach=user) | Team.objects.filter(players=user)
        self.fields["team"].queryset = mine.distinct()
        self.fields["team"].required = False