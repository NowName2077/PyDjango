from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm
from .access import sync_staff_access
from .models import User

class UserCreateForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "role", "is_approved")

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = UserCreateForm
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "email", "role", "is_approved", "password1", "password2"),
        }),
    )
    fieldsets = UserAdmin.fieldsets + (("Роль", {"fields": ("role", "is_approved")}),)

    list_display = ("username", "email", "first_name", "last_name", "role", "is_approved", "is_staff", "is_active")
    list_filter = ("role", "is_approved", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
    actions = ["approve_users", "unapprove_users"]

    def save_related(self, request, form, formsets, change):
        # после сохранения групп из формы: иначе форма перезапишет группу Coaches
        super().save_related(request, form, formsets, change)
        sync_staff_access(form.instance)

    @admin.action(description="Подтвердить выбранных пользователей")
    def approve_users(self, request, queryset):
        for user in queryset:
            user.is_approved = True
            user.save()
            sync_staff_access(user)

    @admin.action(description="Снять подтверждение")
    def unapprove_users(self, request, queryset):
        for user in queryset:
            user.is_approved = False
            user.save()
            sync_staff_access(user)

