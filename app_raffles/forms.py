# app_raffles/forms.py
from decimal import Decimal
from django import forms
from django.utils.safestring import mark_safe
from django.core.exceptions import ValidationError
from django.apps import apps


class RaffleAdminForm(forms.ModelForm):
    ticket_price = forms.DecimalField(
        label="Preço do bilhete (R$)",
        max_digits=10,
        decimal_places=2,
        localize=True,
        widget=forms.TextInput(
            attrs={
                "class": "vTextField",
                "inputmode": "decimal",
            }
        ),
    )

    class Meta:
        # Não importar o model aqui para evitar circular imports;
        # definiremos dinamicamente no __init__.
        model = None
        fields = (
            "title",
            "description",
            "ticket_price",
            "digits_per_ticket",
            "max_tickets",
            "max_tickets_per_user",
            
            "prize_cost",
            "expected_revenue",
            "expected_profit",

            "status",
            "ends_at",
            "slug",
            "winner_number",
            "winner_user",
        )
        labels = {
            "id_code": "Código:",
            "title": "Título da rifa:",
            "description": "Prêmio:",
            "max_tickets": "Máximo de bilhetes:",
            "max_tickets_per_user": "Máximo de bilhetes por usuário:",
            "digits_per_ticket": "Dígitos do bilhete:",
            "status": "Situação:",
            "prize_cost": "Custo do prêmio (R$):",
            "expected_revenue": "Faturamento esperado (R$):",
            "expected_profit": "Lucro esperado (R$):",
        }
        help_texts = {
            "max_tickets": "Máximo de bilhetes da rifa",
            "max_tickets_per_user": "Máximo de bilhetes que cada usuário pode comprar",
            "prize_cost": "Valor pago pelo prêmio que será rifado.",
            "expected_revenue": "Valor total estimado caso todos os bilhetes sejam vendidos.",
            "expected_profit": "Lucro estimado da rifa (faturamento menos custo do prêmio).",
        }

    class Media:
        # caminho relativo dentro de static/
        js = (
            "app_raffles/js/raffle_ticket_price_mask.js",
            "app_raffles/js/raffle_digits_autofill.js",
            "app_raffles/js/raffle_financial_calc.js",
        )

    def __init__(self, *args, **kwargs):
        # Define dinamicamente o model para quebrar possível circular import
        if self.Meta.model is None:
            try:
                self.Meta.model = apps.get_model("app_raffles", "Raffle")
            except LookupError:
                # Se por algum motivo o model não existir ainda (hot-reload), ignoramos e deixamos o form funcionar
                pass

        super().__init__(*args, **kwargs)

        # ------------------------------
        # Ajuda dinâmica para o campo digits_per_ticket (HTML seguro)
        # ------------------------------
        lines = []
        for n in range(1, 6):
            min_str = str(0).zfill(n)
            max_str = "9" * n
            possibilities = 10 ** n
            poss_fmt = f"{possibilities:,}".replace(",", ".")
            lines.append(
                f"<li><strong>{n} dígito{'s' if n > 1 else ''}</strong> → {min_str} até {max_str} ({poss_fmt} possibilidades)</li>"
            )

        help_html = (
            "<p><strong>Lista de intervalos por quantidade de dígitos</strong></p>"
            "<ul>"
            + "".join(lines)
            + "</ul>"
        )

        # Aplica help_text com HTML seguro (se o campo existir)
        if "digits_per_ticket" in self.fields:
            self.fields["digits_per_ticket"].help_text = mark_safe(help_html)

        # Mantém ticket_price em centavos para o JS formatar corretamente
        if self.instance and getattr(self.instance, "pk", None) and getattr(self.instance, "ticket_price", None) is not None:
            self.initial["ticket_price"] = self.instance.ticket_price

        # Sugestão inicial para max_tickets / max_tickets_per_user baseado em digits_per_ticket
        # Só preenche se esses campos estiverem vazios (render do servidor).
        try:
            digits_val = None
            # Se existe dado vindo de form POST (self.data) use-o; útil em páginas de edição com POST incompleto
            if hasattr(self, "data") and self.data and self.data.get("digits_per_ticket"):
                try:
                    digits_val = int(self.data.get("digits_per_ticket"))
                except Exception:
                    digits_val = None
            elif self.instance and getattr(self.instance, "digits_per_ticket", None):
                digits_val = getattr(self.instance, "digits_per_ticket")
            elif "digits_per_ticket" in self.initial:
                digits_val = self.initial.get("digits_per_ticket")

            if digits_val:
                possibilities = 10 ** int(digits_val)
                # somente sugere se não houver valor inicial preenchido
                if not self.initial.get("max_tickets") and (self.instance is None or not getattr(self.instance, "max_tickets", None)):
                    self.initial["max_tickets"] = possibilities
                if not self.initial.get("max_tickets_per_user") and (self.instance is None or not getattr(self.instance, "max_tickets_per_user", None)):
                    self.initial["max_tickets_per_user"] = possibilities
        except Exception:
            # não falhar o formulário inicial por causa do suggestion
            pass

    def clean_ticket_price(self):
        value = self.cleaned_data.get("ticket_price")
        if value is None:
            return 0
        centavos = int((value * 100).quantize(Decimal("1")))
        return centavos

    def clean(self):
        """
        Validações:
        - max_tickets e max_tickets_per_user não podem exceder 10 ** digits_per_ticket
        - max_tickets_per_user não pode exceder max_tickets
        - mensagens em português
        """
        cleaned = super().clean()
        digits = cleaned.get("digits_per_ticket")
        max_tickets = cleaned.get("max_tickets")
        max_per_user = cleaned.get("max_tickets_per_user")

        if digits is None:
            return cleaned  # se não definido, outras validações não aplicam

        try:
            limit = 10 ** int(digits)
        except Exception:
            limit = None

        if limit:
            if max_tickets is not None and max_tickets > limit:
                self.add_error(
                    "max_tickets",
                    ValidationError(
                        f"O máximo de bilhetes da rifa ({max_tickets:,}) excede o limite para {digits} dígito(s): {limit:,}.",
                        code="invalid",
                    ),
                )

            if max_per_user is not None and max_per_user > limit:
                self.add_error(
                    "max_tickets_per_user",
                    ValidationError(
                        f"O máximo por usuário ({max_per_user:,}) excede o limite para {digits} dígito(s): {limit:,}.",
                        code="invalid",
                    ),
                )

            if max_tickets is not None and max_per_user is not None and max_per_user > max_tickets:
                self.add_error(
                    "max_tickets_per_user",
                    ValidationError(
                        "Máximo de bilhetes por usuário não pode ser maior que o máximo de bilhetes da rifa.",
                        code="invalid",
                    ),
                )

        return cleaned
