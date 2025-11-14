# app_core/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.urls import reverse
from .models import Profile
from .forms import ProfileInlineForm

class ProfileInline(admin.StackedInline):
    model = Profile
    form = ProfileInlineForm
    can_delete = False
    fk_name = "user"
    extra = 0
    fields = ("avatar_upload", "avatar_preview", "avatar_name", "avatar_content_type")
    readonly_fields = ("avatar_preview",)
    def avatar_preview(self, obj):
        if obj and obj.avatar_bytes:
            url = reverse("core-avatar", args=[obj.user_id])
            return format_html('<img src="{}" style="height:80px;border-radius:8px;" />', url)
        return "—"
    avatar_preview.short_description = "Prévia"

class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)

admin.site.unregister(User)
admin.site.register(User, UserAdmin)

#@admin.register(Profile)
#class ProfileAdmin(admin.ModelAdmin):
#    list_display = ("user", "has_avatar")
