# app_raffles/admin.py
from django.contrib import admin, messages
from django import forms
from django.contrib.admin.helpers import ActionForm  # <- IMPORTE AQUI
from .models import Lottery, Raffle, RaffleNumber, Order, OrderItem, Payment

# ====== ActionForm personalizada (precisa herdar de helpers.ActionForm) ======
class RaffleActionForm(ActionForm):
    digits = forms.IntegerField(
        required=False, min_value=1, max_value=9,
        label="Dígitos p/ gerar (opcional)",
        help_text="Gera números 0..(10^dígitos - 1) sem duplicidade"
    )

# ====== Lottery ======
@admin.register(Lottery)
class LotteryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "start_date", "end_date")
    search_fields = ("name", "description")
    list_filter = ("start_date", "end_date")

# ====== Raffle ======
@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    list_display = (
        "id", "title", "status", "lottery",
        "number_min", "number_max", "ticket_price_cents",
        "max_tickets_per_user", "created_at"
    )
    list_filter = ("status", "lottery", "created_at")
    search_fields = ("title", "description")
    autocomplete_fields = ("lottery",)
    readonly_fields = ("created_at", "updated_at")
    actions = ["gerar_numeros_por_digitos", "gerar_numeros_por_faixa"]
    action_form = RaffleActionForm  # <- usa a ActionForm correta

    @admin.action(description="Gerar números por dígitos (usa campo acima)")
    def gerar_numeros_por_digitos(self, request, queryset):
        # O campo 'action' é provido pela ActionForm base; aqui usamos só 'digits'
        digits_raw = request.POST.get("digits")
        if not digits_raw:
            self.message_user(
                request,
                "Informe o campo 'Dígitos p/ gerar' acima da lista e execute novamente.",
                level=messages.WARNING,
            )
            return
        try:
            digits = int(digits_raw)
        except ValueError:
            self.message_user(request, "O valor de 'dígitos' deve ser inteiro.", level=messages.ERROR)
            return

        total_sum = 0
        for raffle in queryset:
            try:
                total_sum += raffle.generate_numbers_by_digits(digits)
            except Exception as e:
                self.message_user(request, f"Erro em '{raffle}': {e}", level=messages.ERROR)
        self.message_user(
            request,
            f"Números gerados (sem duplicar): total = {total_sum}.",
            level=messages.SUCCESS,
        )

    @admin.action(description="Gerar números por faixa (number_min..number_max)")
    def gerar_numeros_por_faixa(self, request, queryset):
        total = 0
        for raffle in queryset:
            try:
                total += raffle.generate_numbers()
            except Exception as e:
                self.message_user(request, f"Erro em '{raffle}': {e}", level=messages.ERROR)
        self.message_user(
            request,
            f"Números por faixa gerados (sem duplicar): {total}.",
            level=messages.SUCCESS,
        )

# ====== RaffleNumber ======
@admin.register(RaffleNumber)
class RaffleNumberAdmin(admin.ModelAdmin):
    list_display = ("id", "raffle", "number_value", "reserved_until", "sold_to_user")
    list_filter = ("raffle", "reserved_until", "sold_to_user")
    search_fields = ("number_value",)
    autocomplete_fields = ("raffle", "sold_to_user")
    ordering = ("raffle", "number_value")

    def has_add_permission(self, request):
        # Números devem ser gerados via ações
        return False

# ====== Order / OrderItem / Payment ======
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    autocomplete_fields = ("raffle_number",)

class PaymentInline(admin.StackedInline):
    model = Payment
    extra = 0

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "created_at", "expires_at")
    list_filter = ("status", "created_at", "expires_at")
    search_fields = ("user__username", "user__email")
    autocomplete_fields = ("user",)
    inlines = [OrderItemInline, PaymentInline]

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "raffle_number")
    autocomplete_fields = ("order", "raffle_number")
    search_fields = ("order__id", "raffle_number__number_value")

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "provider", "provider_txid", "amount_cents", "paid_at")
    list_filter = ("provider", "paid_at")
    search_fields = ("provider_txid",)
    autocomplete_fields = ("order",)
