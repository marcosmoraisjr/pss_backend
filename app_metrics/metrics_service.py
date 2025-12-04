# app_metrics/metrics_service.py
from app_raffles.models import Raffle
from app_raffles.models.raffle_tickets_model import RaffleTicket

def count_raffles_by_status(status: str) -> int:
    if not status:
        return 0
    return Raffle.objects.filter(status__iexact=status).count()


def count_tickets_by_status(status: str) -> int:
    if not status:
        return 0
    return RaffleTicket.objects.filter(status__iexact=status).count()
