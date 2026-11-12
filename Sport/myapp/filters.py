from django import forms

from .models import Team


class MatchFilterForm(forms.Form):
    RESULT_CHOICES = [
        ("", "Любой результат"),
        ("win", "Победа"),
        ("draw", "Ничья"),
        ("loss", "Поражение"),
        ("pending", "Не сыгран"),
    ]

    team = forms.ModelChoiceField(
        queryset=Team.objects.none(), required=False,
        empty_label="Все команды", label="Команда",
    )
    date_from = forms.DateField(
        required=False, label="С даты",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    date_to = forms.DateField(
        required=False, label="По дату",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    result = forms.ChoiceField(choices=RESULT_CHOICES, required=False, label="Результат")

    def __init__(self, *args, teams, allow_pending=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["team"].queryset = teams
        if not allow_pending:
            self.fields["result"].choices = [
                c for c in self.RESULT_CHOICES if c[0] != "pending"
            ]

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("date_from"), cleaned.get("date_to")
        if start and end and start > end:
            raise forms.ValidationError("Дата «С» не может быть позже даты «По».")
        return cleaned

    def filter(self, queryset):
        if not self.is_valid():  # не заполнена или содержит ошибки
            return queryset
        data = self.cleaned_data
        if data["team"]:
            queryset = queryset.filter(team=data["team"])
        if data["date_from"]:
            queryset = queryset.filter(date__date__gte=data["date_from"])
        if data["date_to"]:
            queryset = queryset.filter(date__date__lte=data["date_to"])
        if data["result"]:
            queryset = queryset.by_result(data["result"])
        return queryset
