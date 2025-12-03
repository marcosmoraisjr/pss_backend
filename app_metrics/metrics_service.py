from app_raffles.models import Raffle


def count_active_raffles() -> int:
    return Raffle.objects.filter(status="active").count()


def count_finished_raffles() -> int:
    return Raffle.objects.filter(status="finished").count()


def count_canceled_raffles() -> int:
    return Raffle.objects.filter(status="canceled").count()


def count_draft_raffles() -> int:
    return Raffle.objects.filter(status="draft").count()
