from datetime import datetime
from typing import Iterable, Optional

from django.db import transaction
from django.db.models import Count, Q

from app_core.errors import HttpError
from app_raffles.models import Raffle, RaffleTicket

MAX_IMAGES_PER_RAFFLE = 3
NOT_PROVIDED = object()


def _get_valid_raffle_status() -> set[str]:
    return {choice[0] for choice in Raffle.Status.choices}


def _validate_raffle_status(status: str) -> None:
    valid_status = _get_valid_raffle_status()
    if status not in valid_status:
        raise HttpError.bad_request(
            message="Status de rifa inválido",
            code="invalid_raffle_status",
            details={
                "status": status,
                "allowed": list(valid_status),
            },
        )


def _raffle_queryset_with_stats():
    return Raffle.objects.select_related("winner_user").annotate(
        tickets_sold=Count(
            "tickets",
            filter=Q(tickets__status=RaffleTicket.Status.PURCHASED),
        ),
        participants_count=Count(
            "tickets__user",
            filter=Q(tickets__status=RaffleTicket.Status.PURCHASED),
            distinct=True,
        ),
    )


def _attach_raffle_stats(raffle: Raffle) -> Raffle:
    stats = (
        RaffleTicket.objects.filter(
            raffle=raffle, status=RaffleTicket.Status.PURCHASED
        ).aggregate(
            tickets_sold=Count("id"),
            participants_count=Count("user", distinct=True),
        )
    )
    raffle.tickets_sold = stats.get("tickets_sold") or 0
    raffle.participants_count = stats.get("participants_count") or 0
    return raffle


def _validate_raffle_values(
    *,
    ticket_price: int,
    max_tickets: int,
    max_tickets_per_user: Optional[int],
    status: str,
    ends_at: datetime,
    winner_number: Optional[int] = None,
) -> None:
    if ends_at is None:
        raise HttpError.bad_request(
            message="Data de encerramento obrigatória",
            code="missing_ends_at",
            details={"ends_at": ends_at},
        )

    if ticket_price <= 0:
        raise HttpError.bad_request(
            message="O preço do bilhete deve ser maior que zero",
            code="invalid_ticket_price",
            details={"ticket_price": ticket_price},
        )

    if max_tickets <= 0:
        raise HttpError.bad_request(
            message="A quantidade máxima de bilhetes deve ser maior que zero",
            code="invalid_max_tickets",
            details={"max_tickets": max_tickets},
        )

    if max_tickets_per_user is not None:
        if max_tickets_per_user <= 0:
            raise HttpError.bad_request(
                message="O máximo de bilhetes por usuário deve ser maior que zero",
                code="invalid_max_tickets_per_user",
                details={"max_tickets_per_user": max_tickets_per_user},
            )

        if max_tickets_per_user > max_tickets:
            raise HttpError.bad_request(
                message="máximo de bilhetes por usuário não pode ser maior que o total de bilhetes",
                code="max_tickets_per_user_greater_than_max_tickets",
                details={
                    "max_tickets_per_user": max_tickets_per_user,
                    "max_tickets": max_tickets,
                },
            )

    _validate_raffle_status(status)
    if winner_number is not None:
        if winner_number <= 0:
            raise HttpError.bad_request(
                message="O número vencedor deve ser maior que zero",
                code="invalid_winner_number",
                details={"winner_number": winner_number},
            )
        if winner_number > max_tickets:
            raise HttpError.bad_request(
                message="O número vencedor não pode exceder o total de bilhetes",
                code="winner_number_greater_than_max_tickets",
                details={
                    "winner_number": winner_number,
                    "max_tickets": max_tickets,
                },
            )


def list_raffles(*, status: Optional[str] = None) -> Iterable[Raffle]:
    qs = _raffle_queryset_with_stats()

    if status is not None:
        _validate_raffle_status(status)
        qs = qs.filter(status=status)

    return qs


def get_raffle_by_id(raffle_id: str) -> Raffle:
    try:
        return _raffle_queryset_with_stats().get(pk=raffle_id)
    except Raffle.DoesNotExist:
        raise HttpError.not_found(
            message="Rifa não encontrada",
            code="raffle_not_found",
            details={"raffle_id": raffle_id},
        )


def get_raffle_by_slug(slug: str) -> Raffle:
    try:
        return _raffle_queryset_with_stats().get(slug=slug)
    except Raffle.DoesNotExist:
        raise HttpError.not_found(
            message="Rifa não encontrada",
            code="raffle_not_found",
            details={"slug": slug},
        )


@transaction.atomic
def create_raffle(
    *,
    title: str,
    description: str,
    ticket_price: int,
    max_tickets: int,
    max_tickets_per_user: Optional[int] = None,
    ends_at: datetime,
    winner_number: Optional[int] = None,
    winner_user=None,
    status: str,
) -> Raffle:
    _validate_raffle_values(
        ticket_price=ticket_price,
        max_tickets=max_tickets,
        max_tickets_per_user=max_tickets_per_user,
        status=status,
        ends_at=ends_at,
        winner_number=winner_number,
    )

    try:
        raffle = Raffle.objects.create(
            title=title,
            description=description,
            ticket_price=ticket_price,
            max_tickets=max_tickets,
            max_tickets_per_user=max_tickets_per_user,
            ends_at=ends_at,
            winner_number=winner_number,
            winner_user=winner_user,
            status=status,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao criar rifa",
            code="raffle_create_failed",
            details={"error": str(exc)},
        )

    return _attach_raffle_stats(raffle)


@transaction.atomic
def update_raffle(
    raffle: Raffle,
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    ticket_price: Optional[int] = None,
    max_tickets: Optional[int] = None,
    max_tickets_per_user: Optional[int] = None,
    ends_at: Optional[datetime] = None,
    winner_number=NOT_PROVIDED,
    winner_user=NOT_PROVIDED,
    status: Optional[str] = None,
) -> Raffle:
    final_ticket_price = ticket_price if ticket_price is not None else raffle.ticket_price
    final_max_tickets = max_tickets if max_tickets is not None else raffle.max_tickets
    final_max_per_user = (
        max_tickets_per_user
        if max_tickets_per_user is not None
        else raffle.max_tickets_per_user
    )
    final_ends_at = ends_at if ends_at is not None else raffle.ends_at
    final_status = status if status is not None else raffle.status
    final_winner_number = (
        raffle.winner_number
        if winner_number is NOT_PROVIDED
        else winner_number
    )

    _validate_raffle_values(
        ticket_price=final_ticket_price,
        max_tickets=final_max_tickets,
        max_tickets_per_user=final_max_per_user,
        ends_at=final_ends_at,
        winner_number=final_winner_number,
        status=final_status,
    )

    if title is not None:
        raffle.title = title

    if description is not None:
        raffle.description = description

    if ticket_price is not None:
        raffle.ticket_price = ticket_price

    if max_tickets is not None:
        raffle.max_tickets = max_tickets

    if max_tickets_per_user is not None:
        raffle.max_tickets_per_user = max_tickets_per_user

    if ends_at is not None:
        raffle.ends_at = ends_at

    if winner_number is not NOT_PROVIDED:
        raffle.winner_number = winner_number

    if winner_user is not NOT_PROVIDED:
        raffle.winner_user = winner_user

    if status is not None:
        raffle.status = status

    try:
        raffle.save()
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao atualizar rifa",
            code="raffle_update_failed",
            details={"error": str(exc)},
        )

    return _attach_raffle_stats(raffle)


@transaction.atomic
def delete_raffle(raffle: Raffle) -> None:
    try:
        raffle.delete()
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao excluir rifa",
            code="raffle_delete_failed",
            details={"error": str(exc), "raffle_id": str(raffle.pk)},
        )
