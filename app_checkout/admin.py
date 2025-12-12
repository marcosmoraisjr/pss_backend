from django.contrib import admin
from .models import Checkout


@admin.register(Checkout)
class CheckoutAdmin(admin.ModelAdmin):
    list_display = [
        "id_code",
        "user",
        "raffle",
        "status",
        "tickets_quantity",
        "total_amount",
        "expires_at",
        "created_at",
    ]
    list_filter = ["status", "raffle", "created_at"]
    search_fields = ["user__email", "user__phone", "raffle__title"]
    readonly_fields = [
        "id",
        "id_code",
        "user",
        "raffle",
        "tickets_quantity",
        "total_amount",
        "order",
        "created_at",
        "updated_at",
        "completed_at",
    ]
    ordering = ["-created_at"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
