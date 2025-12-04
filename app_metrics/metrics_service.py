from app_raffles.models import Raffle
from app_raffles.models.raffle_tickets_model import RaffleTicket

def count_active_raffles() -> int:
    return Raffle.objects.filter(status="active").count()


def count_finished_raffles() -> int:
    return Raffle.objects.filter(status="finished").count()


def count_canceled_raffles() -> int:
    return Raffle.objects.filter(status="canceled").count()


def count_draft_raffles() -> int:
    return Raffle.objects.filter(status="draft").count()


def count_tickets_available():
    return RaffleTicket.objects.available().count()


def count_tickets_reserved():
    return RaffleTicket.objects.reserved().count()


def count_tickets_purchased():
    return RaffleTicket.objects.purchased().count()


def count_tickets_canceled():
    return RaffleTicket.objects.canceled().count()
