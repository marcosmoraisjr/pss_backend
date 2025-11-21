from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.admin import GroupAdmin
from django.utils.html import format_html, escape
from django.urls import reverse

from .models import Avatar
from .forms import AvatarInlineForm

User = get_user_model()

if Group in admin.site._registry:
    admin.site.unregister(Group)

class CustomGroupAdmin(GroupAdmin):
    list_display = ("id", "name")

admin.site.register(Group, CustomGroupAdmin)



class AvatarInline(admin.StackedInline):
    model = Avatar
    can_delete = False
    verbose_name_plural = "Avatar"
    fk_name = "user"
    max_num = 1
    form = AvatarInlineForm

    fields = (("avatar_upload", "user_avatar"), "avatar_name", "avatar_content_type")
    readonly_fields = ("user_avatar", "avatar_name", "avatar_content_type")

    def has_add_permission(self, request, obj=None):
        return False

    def get_formset(self, request, obj=None, **kwargs):
        if obj is not None:
            Avatar.objects.get_or_create(user=obj)
        return super().get_formset(request, obj, **kwargs)



@admin.register(User)
class CustomUserAdmin(admin.ModelAdmin):
    list_per_page = 10
    inlines = (AvatarInline,)

    # LISTA DE USUÁRIOS
    list_display = (
        "avatar_list_display",
        "id",
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
    )

    search_fields = ("email", "first_name", "last_name")
    ordering = ("id",)

    readonly_fields = (
        "id",
        "avatar_preview_in_general",
        "last_login",
        "date_joined",
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "id",
                    "email",
                    "password",
                )
            },
        ),
        (
            "Informações pessoais",
            {
                "fields": (
                    "first_name",
                    "last_name",
                )
            },
        ),
        (
            "Avatar",
            {
                "fields": ("avatar_preview_in_general",),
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
                    "date_joined",
                )
            },
        ),
    )


    @admin.display(description="Avatar")
    def avatar_list_display(self, obj):
        try:
            avatar_obj = obj.avatar
        except Avatar.DoesNotExist:
            avatar_obj, _ = Avatar.objects.get_or_create(user=obj)

        if avatar_obj and avatar_obj.avatar_bytes:
            url = reverse("users-avatar", args=[obj.id])
            return format_html(
                '<img src="{}" width="32" height="32" style="border-radius:4px; object-fit:cover;" />',
                escape(url),
            )

        return format_html(
            '<span style="display:inline-block; width:32px; height:32px; text-align:center; '
            'font-size:16px; border:1px solid #ccc; border-radius:4px; background:#eee;">👤</span>'
        )


    @admin.display(description="Avatar")
    def avatar_preview_in_general(self, obj):
        if obj is None:
            return ""

        try:
            avatar_obj = obj.avatar
        except Avatar.DoesNotExist:
            avatar_obj, _ = Avatar.objects.get_or_create(user=obj)

        if avatar_obj and avatar_obj.avatar_bytes:
            url = reverse("users-avatar", args=[obj.id])
            return format_html(
                '<img src="{}" width="64" height="64" style="border-radius:5px;" />',
                escape(url),
            )

        return format_html(
            '<span style="display:inline-block; width:64px; height:64px; text-align:center; '
            'font-size:32px; border:1px solid #ccc; border-radius:5px; background:#eee;">👤</span>'
        )
