# app_raffles/admin.py
from django.contrib import admin, messages
from django.utils.html import format_html
from django.db import transaction, models
from django import forms
from django.conf import settings
from django.urls import reverse, path
from django.shortcuts import redirect
from django.utils.translation import gettext_lazy as _

import re
from decimal import Decimal, InvalidOperation

from .models import Raffle, RaffleNumber, RaffleSellerLink

# Ajustes de verbose
RaffleNumber._meta.verbose_name = "Bilhete por Rifa"
RaffleNumber._meta.verbose_name_plural = "Bilhetes por Rifa"

# ----------------------------------------------------------------------------- 
# ADIÇÃO: CONFIGURAÇÃO DE GRUPOS AUTORIZADOS E HELPER
# ----------------------------------------------------------------------------- 
# Configure aqui os nomes dos grupos que poderão executar o recalculo.
ALLOWED_GROUPS = ("raffle_admins", "finance")

def user_in_allowed_group(user):
    """Retorna True se user for superuser ou pertencer a um dos ALLOWED_GROUPS."""
    if user is None:
        return False
    if user.is_active and user.is_superuser:
        return True
    return user.groups.filter(name__in=ALLOWED_GROUPS).exists()

# ----------------------------------------------------------------------------- 
# Helpers de parse para o form da Rifa
# ----------------------------------------------------------------------------- 
def _parse_int(raw, *, allow_blank=False):
    if raw in (None, ""):
        if allow_blank:
            return None
        raise forms.ValidationError("Informe um número inteiro.")
    s = str(raw).strip()
    s = re.sub(r"[^0-9]", "", s)
    if s == "":
        if allow_blank:
            return None
        raise forms.ValidationError("Informe um número inteiro.")
    try:
        return int(s)
    except ValueError:
        raise forms.ValidationError("Informe um número inteiro.")

def _parse_brl_decimal(raw):
    if raw in (None, ""):
        return None
    if isinstance(raw, (float, Decimal, int)):
        return Decimal(str(raw))
    s = str(raw).strip().replace("R$", "").strip()
    s = s.replace(".", "")
    s = s.replace(",", ".")
    s = re.sub(r"[^0-9.]", "", s)
    if s.count(".") > 1 or s in ("", "."):
        raise InvalidOperation("Formato inválido")
    return Decimal(s)

# ----------------------------------------------------------------------------- 
# Form do Admin da Rifa
# ----------------------------------------------------------------------------- 
class RaffleAdminForm(forms.ModelForm):
    digits = forms.CharField(
        required=True,
        label="Quantidade de dígitos",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )
    number_min = forms.CharField(
        required=True,
        label="Bilhete mínimo",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )
    number_max = forms.CharField(
        required=True,
        label="Bilhete máximo",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )
    max_tickets_per_user = forms.CharField(
        required=False,
        label="Máximo de bilhetes por usuário",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )
    ticket_price = forms.CharField(
        required=True,
        label="Preço do bilhete (R$)",
        help_text="Informe o preço no formato brasileiro, ex.: 1,50",
        widget=forms.TextInput(attrs={
            "placeholder": "1,50",
            "inputmode": "decimal",
            "autocomplete": "off",
            "style": "max-width: 320px;",
        }),
    )

    class Meta:
        model = Raffle
        fields = "__all__"

    def clean_digits(self):
        val = _parse_int(self.cleaned_data.get("digits"))
        if val < 1 or val > 9:
            raise forms.ValidationError("Os dígitos devem estar entre 1 e 9.")
        return val

    def clean_number_min(self):
        return _parse_int(self.cleaned_data.get("number_min"))

    def clean_number_max(self):
        return _parse_int(self.cleaned_data.get("number_max"))

    def clean_max_tickets_per_user(self):
        val = _parse_int(self.cleaned_data.get("max_tickets_per_user"), allow_blank=True)
        if val is not None and val < 1:
            raise forms.ValidationError("Se informado, deve ser um inteiro ≥ 1.")
        return val

    def clean_ticket_price(self):
        raw = self.cleaned_data.get("ticket_price")
        try:
            val = _parse_brl_decimal(raw)
        except InvalidOperation:
            raise forms.ValidationError("Informe um valor válido. Ex.: 1,50")
        if val is None or val <= 0:
            raise forms.ValidationError("O preço deve ser maior que 0.")
        return val.quantize(Decimal("0.01"))

# ----------------------------------------------------------------------------- 
# Inline: Links de Vendedor dentro de Rifa
# ----------------------------------------------------------------------------- 
class RaffleSellerLinkInline(admin.TabularInline):
    model = RaffleSellerLink
    extra = 0
    can_delete = True
    show_change_link = False
    autocomplete_fields = ["seller_user"]

    fields = (
        "seller_user",
        "commission_percent",
        "is_active",
        "expires_at",
        "code_ro",
        "seller_url_ro", 
        "attributed_orders_ro",
        "actions_ro",
    )

    readonly_fields = fields

    class Media:
        js = ("admin/js/jquery.init.js",)

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def code_ro(self, obj):
        return format_html("<code>{}</code>", obj.code) if obj and obj.pk and obj.code else "—"
    code_ro.short_description = "Código"

    def seller_url_ro(self, obj):
        if not obj or not obj.pk or not obj.code:
            return "—"
        base_url = getattr(settings, "PLATFORM_URL", "")
        url = f"{base_url}/r/{obj.code}/"
        return url
    seller_url_ro.short_description = "Link do vendedor"

    def attributed_orders_ro(self, obj):
        return obj.attributed_orders if obj and obj.pk else 0
    attributed_orders_ro.short_description = "Pedidos atribuídos"

    def actions_ro(self, obj):
        if not obj or not obj.pk:
            return "—"

        # CORREÇÃO: nome de URL do admin tem o formato admin:<app_label>_<modelname>_change
        change_url = reverse("admin:app_raffles_rafflesellerlink_change", args=[obj.pk])
        delete_url = reverse("admin:app_raffles_rafflesellerlink_delete", args=[obj.pk])

        return format_html(
            '<a href="{}" class="changelink" title="Editar">'
            '<img src="/static/admin/img/icon-changelink.svg" alt="Editar" /></a>'
            '&nbsp;'
            '<a href="{}" class="deletelink" title="Remover">'
            '<img src="/static/admin/img/icon-deletelink.svg" alt="Remover" /></a>',
            change_url,
            delete_url,
        )
    actions_ro.short_description = "Ações"

# ----------------------------------------------------------------------------- 
# Admin da Rifa
# ----------------------------------------------------------------------------- 
@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    list_per_page = 5
    
    form = RaffleAdminForm

    # Mantém TextInput para DecimalField, mas os nossos campos já são CharField
    formfield_overrides = {
        models.DecimalField: {'widget': forms.TextInput(attrs={
            'inputmode': 'decimal',
            'autocomplete': 'off',
        })}
    }

    inlines = [RaffleSellerLinkInline]

    list_display = (
        "status_badge",
        "id",
        "title",
        "categoria_pt",
        "preco_bilhete_pt",
        "total_arrecadado_pt", #total_arrecadado_pt
        "inicio",
        "fim",
        "number_min",
        "number_max",
        "created_by",
        "created_at",
    )
    list_display_links = ("id", "title")
    search_fields = ("title", "description")
    list_filter = ("category", "status", "created_by")
    date_hierarchy = "start_date"
    ordering = ("-created_at",)
    readonly_fields = ("created_by", "created_at", "updated_at", "preview_imagem_1")
    raw_id_fields = ("winner_user",)

    fieldsets = (
        ("Informações da Rifa", {
            "fields": (
                "title", "description", "category",
                "image_1", "image_2", "image_3", "image_4", "image_5",
                "preview_imagem_1",
            )
        }),
        ("Regras da Rifa", {
            "fields": ("digits", "number_min", "number_max", "ticket_price", "max_tickets_per_user")
        }),
        ("Datas e Status", {"fields": ("start_date", "end_date", "status")}),
        ("Resultado", {"fields": ("winner_number", "winner_user")}),
        ("Controle", {"fields": ("created_by", "created_at", "updated_at")}),
    )

    # ADIÇÃO: adicionamos a ação de recalcular ao conjunto de actions, sem remover a existente
    actions = ["gerar_bilhetes_por_digitos", "action_recalculate_selected_total_revenue"]

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "app_raffles/raffle_suggest.js",
            "app_raffles/raffle_price_mask.js",
        )

    def categoria_pt(self, obj):
        return obj.get_category_display()
    categoria_pt.short_description = "Categoria"
    categoria_pt.admin_order_field = "category"

    def preco_bilhete_pt(self, obj):
        try:
            val = obj.ticket_price or 0
            return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        except Exception:
            return "R$ 0,00"
    preco_bilhete_pt.short_description = "Preço do bilhete"
    preco_bilhete_pt.admin_order_field = "ticket_price"

    def total_arrecadado_pt(self, obj):
        try:
            val = obj.total_revenue or 0
            return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        except Exception:
            return "R$ 0,00"
    total_arrecadado_pt.short_description = "Total Arrecadado"
    total_arrecadado_pt.admin_order_field = "total_revenue"

    def status_badge(self, obj: Raffle):
        mapping = {
            Raffle.Status.ATIVA: ("#22c55e", "Ativa"),
            Raffle.Status.ENCERRADA: ("#f59e0b", "Encerrada"),
            Raffle.Status.SORTEADA: ("#3b82f6", "Sorteada"),
            Raffle.Status.CANCELADA: ("#6b7280", "Cancelada"),
        }
        color, label = mapping.get(obj.status, ("#6b7280", obj.get_status_display()))
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:12px;'
            'background:{};color:#fff;font-weight:600;">{}</span>',
            color, label
        )
    status_badge.short_description = "Status"
    status_badge.admin_order_field = "status"

    def inicio(self, obj):
        return obj.start_date.strftime("%d/%m/%Y %H:%M") if obj.start_date else "-"
    inicio.short_description = "Início"
    inicio.admin_order_field = "start_date"

    def fim(self, obj):
        return obj.end_date.strftime("%d/%m/%Y %H:%M") if obj.end_date else "-"
    fim.short_description = "Fim"
    fim.admin_order_field = "end_date"

    def preview_imagem_1(self, obj):
        if obj.image_1:
            try:
                return format_html('<img src="{}" style="max-height:120px;border-radius:6px;" />', obj.image_1.url)
            except Exception:
                return "-"
        return "-"
    preview_imagem_1.short_description = "Pré-visualização"

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
        if obj.status != Raffle.Status.CANCELADA:
            obj.sync_numbers_to_range()
            self.message_user(request, "Faixa de números sincronizada.", level=messages.SUCCESS)
        else:
            self.message_user(request, "Rifa cancelada: sincronização ignorada.", level=messages.WARNING)

    def gerar_bilhetes_por_digitos(self, request, queryset):
        total_geral = 0
        with transaction.atomic():
            for raffle in queryset.exclude(status=Raffle.Status.CANCELADA):
                raffle.sync_numbers_to_range()
                total_geral += raffle.number_max - raffle.number_min + 1
        msg = f"Bilhetes sincronizados. Total: {total_geral}."
        self.message_user(request, msg, level=messages.SUCCESS)
    gerar_bilhetes_por_digitos.short_description = "Gerar/sincronizar bilhetes"

    # -------------------------------------------------------------------------
    # ADIÇÃO: urls e view para recalcular TODOS os total_revenue (botão global)
    # -------------------------------------------------------------------------
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "recalculate-total-revenue/",
                self.admin_site.admin_view(self.view_recalculate_all_total_revenue),
                name="app_raffles_recalculate_total_revenue",
            ),
        ]
        return custom_urls + urls

    def changelist_view(self, request, extra_context=None):
        """
        Injeta a URL do botão no contexto para que templates customizados possam mostrar o botão.
        """
        if extra_context is None:
            extra_context = {}
        extra_context["recalculate_all_url"] = reverse("admin:app_raffles_recalculate_total_revenue")
        extra_context["can_recalculate"] = user_in_allowed_group(request.user)
        return super().changelist_view(request, extra_context=extra_context)

    def view_recalculate_all_total_revenue(self, request):
        """View que recalcula o total_revenue para todas as rifas (usuários autorizados apenas)."""
        if not user_in_allowed_group(request.user):
            self.message_user(request, _("Você não tem permissão para executar esta ação."), level=messages.ERROR)
            return redirect("..")

        processed = 0
        errors = 0

        try:
            # Seleciona todas as rifas e trava linha por linha dentro da transação
            with transaction.atomic():
                for raffle in Raffle.objects.all().select_for_update():
                    try:
                        sold_count = RaffleNumber.objects.filter(raffle=raffle, sold_to_user__isnull=False).count()
                        new_total = (Decimal(sold_count) * (raffle.ticket_price or Decimal("0.00"))).quantize(Decimal("0.01"))
                        if raffle.total_revenue != new_total:
                            raffle.total_revenue = new_total
                            raffle.save(update_fields=["total_revenue"])
                        processed += 1
                    except Exception:
                        errors += 1
                        continue
        except Exception as e:
            self.message_user(request, _("Erro ao realizar transação: %(err)s") % {"err": str(e)}, level=messages.ERROR)
            return redirect("..")

        if errors:
            self.message_user(
                request,
                _("Recalculo concluído. Rifas processadas: %(ok)d. Erros: %(err)d.") % {"ok": processed, "err": errors},
                level=messages.WARNING,
            )
        else:
            self.message_user(
                request,
                _("Recalculo concluído com sucesso. Rifas processadas: %(ok)d.") % {"ok": processed},
                level=messages.SUCCESS,
            )
        return redirect("..")

    # -------------------------------------------------------------------------
    # ADIÇÃO: ação para recalcular total_revenue das rifas selecionadas
    # -------------------------------------------------------------------------
    @admin.action(description="Recalcular total_arrecadado das rifas selecionadas")
    def action_recalculate_selected_total_revenue(self, request, queryset):
        if not user_in_allowed_group(request.user):
            self.message_user(request, _("Você não tem permissão para executar esta ação."), level=messages.ERROR)
            return

        updated = 0
        errors = 0

        try:
            with transaction.atomic():
                for raffle in queryset.select_for_update():
                    try:
                        sold_count = RaffleNumber.objects.filter(raffle=raffle, sold_to_user__isnull=False).count()
                        new_total = (Decimal(sold_count) * (raffle.ticket_price or Decimal("0.00"))).quantize(Decimal("0.01"))
                        if raffle.total_revenue != new_total:
                            raffle.total_revenue = new_total
                            raffle.save(update_fields=["total_revenue"])
                        updated += 1
                    except Exception:
                        errors += 1
                        continue
        except Exception as e:
            self.message_user(request, _("Erro ao realizar transação: %(err)s") % {"err": str(e)}, level=messages.ERROR)
            return

        if errors:
            self.message_user(
                request,
                _("Recalculo concluído. Rifas processadas: %(ok)d. Erros: %(err)d.") % {"ok": updated, "err": errors},
                level=messages.WARNING,
            )
        else:
            self.message_user(
                request,
                _("Recalculo concluído com sucesso. Rifas processadas: %(ok)d.") % {"ok": updated},
                level=messages.SUCCESS,
            )

# ----------------------------------------------------------------------------- 
# Admin de Números
# ----------------------------------------------------------------------------- 
@admin.register(RaffleNumber)
class RaffleNumberAdmin(admin.ModelAdmin):
    list_per_page = 5
    list_display = ("id", "numero_formatado", "raffle", "status_badge", "reserved_until", "sold_to_user")
    list_display_links = ("id", "numero_formatado")
    search_fields = ("number_value", "raffle__title", "sold_to_user__username")
    list_filter = ("raffle",)
    ordering = ("raffle", "number_value")
    raw_id_fields = ("raffle", "sold_to_user")

    def numero_formatado(self, obj):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)
    numero_formatado.short_description = "Número"

    def status_badge(self, obj):
        if obj.is_sold:
            color, label = "#3b82f6", "Vendido"
        elif obj.is_reserved:
            color, label = "#ef4444", "No carrinho"
        else:
            color, label = "#22c55e", "Livre"
        return format_html(
            '<span style="display:inline-block;padding:2px 8px;border-radius:12px;'
            'background:{};color:#fff;font-weight:600;">{}</span>',
            color, label
        )

# ----------------------------------------------------------------------------- 
# Admin de links de vendedores
# ----------------------------------------------------------------------------- 
@admin.register(RaffleSellerLink)
class RaffleSellerLinkAdmin(admin.ModelAdmin):
    list_per_page = 5
    list_display = (
        "id",
        "raffle_name",
        "seller_user_display",
        "commission_percent",
        "is_active",
        "expires_at",
        "code",
        "seller_url_ro",   # 👈 novo campo visível na lista
        "attributed_orders",
        "acoes",
    )
    list_filter = ("is_active", "expires_at", "raffle")
    search_fields = (
        "code",
        "seller_user__username",
        "seller_user__first_name",
        "seller_user__last_name",
        "raffle__title",
    )

    autocomplete_fields = ("raffle", "seller_user")

    # Campos somente leitura quando o objeto já existe
    def get_readonly_fields(self, request, obj=None):
        if obj:  # edição
            return ("code", "attributed_orders", "seller_url_ro")
        return ()

    def get_fields(self, request, obj=None):
        base_fields = [
            "raffle",
            "seller_user",
            "commission_percent",
            "is_active",
            "expires_at",
        ]
        if obj:
            base_fields += ["code", "seller_url_ro", "attributed_orders"]
        return base_fields

    # ------------------------------
    # Colunas personalizadas
    # ------------------------------
    def raffle_name(self, obj):
        return obj.raffle.title if obj.raffle else "—"
    raffle_name.short_description = "Rifa"
    raffle_name.admin_order_field = "raffle__title"

    def seller_user_display(self, obj):
        if obj.seller_user:
            full_name = obj.seller_user.get_full_name() or obj.seller_user.username
            return full_name
        return "—"
    seller_user_display.short_description = "Vendedor"
    seller_user_display.admin_order_field = "seller_user__username"

    def seller_url_ro(self, obj):
        """Exibe o link público do vendedor."""
        if not obj or not obj.pk or not obj.code:
            return "—"
        base_url = getattr(settings, "PLATFORM_URL", "").rstrip("/")
        url = f"{base_url}/r/{obj.code}/"
        return format_html('<a href="{}" target="_blank">{}</a>', url, url)
    seller_url_ro.short_description = "Link do vendedor"
    seller_url_ro.admin_order_field = "code"

    # ------------------------------
    # Coluna "Ações" com botão de editar
    # ------------------------------
    def acoes(self, obj):
        if not obj or not obj.pk:
            return "—"
        # CORREÇÃO: nome de URL do admin tem o formato admin:<app_label>_<modelname>_change
        change_url = reverse("admin:app_raffles_rafflesellerlink_change", args=[obj.pk])
        return format_html(
            '<a href="{}" class="changelink" title="Editar">'
            '<img src="/static/admin/img/icon-changelink.svg" alt="Editar" /></a>',
            change_url,
        )
    acoes.short_description = "Ações"
    acoes.allow_tags = True

    # ------------------------------
    # Permissões
    # ------------------------------
    def has_add_permission(self, request):
        return True

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return True

    class Media:
        js = ("admin/js/jquery.init.js",)
