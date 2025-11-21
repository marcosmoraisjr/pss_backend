from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin
from django.contrib.auth.models import Group

User = get_user_model()

if Group in admin.site._registry:
    admin.site.unregister(Group)


class CustomGroupAdmin(GroupAdmin):
    list_display = ("id", "name")


admin.site.register(Group, CustomGroupAdmin)


@admin.register(User)
class CustomUserAdmin(admin.ModelAdmin):
    list_per_page = 10

    list_display = (
        "id",
        "name",
        "cpf",
        "email",
        "phone",
        "is_staff",
        "is_active",
    )

    search_fields = ("email", "name", "cpf", "phone")
    ordering = ("created_at",)

    readonly_fields = (
        "id",
        "last_login",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "id",
                    "name",
                    "email",
                    "cpf",
                    "phone",
                    "password",
                )
            },
        ),
        (
            "Permissões",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (
            "Datas importantes",
            {
                "fields": (
                    "last_login",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )
