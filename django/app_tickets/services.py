from __future__ import annotations

from typing import TYPE_CHECKING

from django.db.models import QuerySet, Count, Q, F, Value
from django.db.models.functions import Greatest

from .models import TicketStatus

if TYPE_CHECKING:
    from app_raffles.models import Raffle


def annotate_raffles_with_available_tickets(qs: QuerySet["Raffle"]) -> QuerySet["Raffle"]:
    """
    Recebe um queryset de Raffle e adiciona:

    - used_tickets: quantidade de bilhetes reservados/pagos
    - available_tickets: max_tickets - used_tickets (nunca menor que 0)

    Toda a lógica de tickets fica aqui (app_tickets).
    """
    return (
        qs.annotate(
            used_tickets=Count(
                "tickets", 
                filter=Q(
                    tickets__status__in=[
                        TicketStatus.RESERVED,
                        TicketStatus.PAID,
                    ]
                ),
                distinct=True,
            )
        )
        .annotate(
            available_tickets=Greatest(
                Value(0),
                F("max_tickets") - F("used_tickets"),
            )
        )
    )
