# app_raffles/forms.py
from decimal import Decimal
from django import forms
from django.utils.safestring import mark_safe

from .models import Raffle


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
        model = Raffle
        fields = (
            "title",
            "description",
            "ticket_price",
            "digits_per_ticket",
            "max_tickets",
            "max_tickets_per_user",
            "status",
            "ends_at",
            "slug",
            "winner_number",
            "winner_user",
        )
        labels = {
            "title": "Título da rifa:",
            "description": "Prêmio:",
            "max_tickets": "Máximo de bilhetes:",
            "max_tickets_per_user": "Máximo de bilhetes por usuário:",
            "digits_per_ticket": "Dígitos do bilhete:",
            "status": "Situação:",
        }
        help_texts = {
            "max_tickets": "Máximo de bilhetes da rifa",
            "max_tickets_per_user": "Máximo de bilhetes que cada usuário pode comprar",
        }

    class Media:
        js = ("admin/js/raffle_ticket_price_mask.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # ------------------------------
        # Ajuda dinâmica para o campo digits_per_ticket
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

        self.fields["digits_per_ticket"].help_text = mark_safe(help_html)

        # Preenche preço com valor decimal correto no admin
        if self.instance and self.instance.pk and self.instance.ticket_price is not None:
            self.initial["ticket_price"] = (Decimal(self.instance.ticket_price) / Decimal("100"))

    def clean_ticket_price(self):
        value = self.cleaned_data.get("ticket_price")
        if value is None:
            return 0
        centavos = int((value * 100).quantize(Decimal("1")))
        return centavos
