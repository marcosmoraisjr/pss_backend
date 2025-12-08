# app_raffles/services/raffle_tickets_services.py

from typing import Iterable, Sequence
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractBaseUser

from app_core.errors import HttpError
from app_raffles.models import Raffle, RaffleTicket
from app_orders.models import Order


DEFAULT_RESERVATION_MINUTES = 15


def _get_valid_ticket_status() -> set[str]:
    return {choice[0] for choice in RaffleTicket.Status.choices}


def _validate_ticket_status(status: str) -> None:
    valid_status = _get_valid_ticket_status()
    if status not in valid_status:
        raise HttpError.bad_request(
            message="Status de bilhete inválido",
            code="invalid_ticket_status",
            details={
                "status": status,
                "allowed": list(valid_status),
            },
        )


def _ensure_raffle_is_active(raffle: Raffle) -> None:
    if raffle.status != Raffle.Status.ACTIVE:
        raise HttpError.bad_request(
            message="Apenas rifas ativas permitem reserva/compra de bilhetes",
            code="raffle_not_active",
            details={
                "raffle_id": str(raffle.pk),
                "raffle_status": raffle.status,
            },
        )


def list_raffle_tickets(
    *,
    raffle: Raffle,
    status: str | None = None,
) -> Iterable[RaffleTicket]:
    qs = RaffleTicket.objects.filter(raffle=raffle).order_by("number")

    if status is not None:
        _validate_ticket_status(status)
        qs = qs.filter(status=status)

    return qs


def get_ticket_by_id(ticket_id: str) -> RaffleTicket:
    try:
        return RaffleTicket.objects.get(pk=ticket_id)
    except RaffleTicket.DoesNotExist:
        raise HttpError.not_found(
            message="Bilhete não encontrado",
            code="ticket_not_found",
            details={"ticket_id": ticket_id},
        )


def get_ticket_by_number(*, raffle: Raffle, number: int) -> RaffleTicket:
    try:
        return RaffleTicket.objects.get(raffle=raffle, number=number)
    except RaffleTicket.DoesNotExist:
        raise HttpError.not_found(
            message="Bilhete não encontrado para esta rifa",
            code="ticket_not_found_for_raffle",
            details={"raffle_id": str(raffle.pk), "number": number},
        )


@transaction.atomic
def initialize_raffle_tickets(*, raffle: Raffle) -> Iterable[RaffleTicket]:
    """
    Gera os bilhetes 1..max_tickets para a rifa.

    Deve ser chamado uma vez por rifa (por ex. após criar a rifa no admin ou via API).
    """
    existing_count = RaffleTicket.objects.filter(raffle=raffle).count()
    if existing_count > 0:
        raise HttpError.bad_request(
            message="A rifa já possui bilhetes gerados",
            code="tickets_already_generated",
            details={
                "raffle_id": str(raffle.pk),
                "existing_tickets": existing_count,
            },
        )

    total = raffle.max_tickets
    if total <= 0:
        raise HttpError.bad_request(
            message="A rifa deve ter quantidade máxima de bilhetes maior que zero",
            code="invalid_max_tickets_for_generation",
            details={
                "raffle_id": str(raffle.pk),
                "max_tickets": raffle.max_tickets,
            },
        )

    tickets = [
        RaffleTicket(
            raffle=raffle,
            number=i,
            status=RaffleTicket.Status.AVAILABLE,
        )
        for i in range(1, total + 1)
    ]

    try:
        RaffleTicket.objects.bulk_create(tickets, batch_size=1000)
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao gerar bilhetes da rifa",
            code="ticket_generation_failed",
            details={"raffle_id": str(raffle.pk), "error": str(exc)},
        )

    return RaffleTicket.objects.filter(raffle=raffle).order_by("number")


def _validate_user_ticket_limit(
    *,
    raffle: Raffle,
    user: AbstractBaseUser,
    new_tickets_count: int,
) -> None:
    if raffle.max_tickets_per_user is None:
        return

    now = timezone.now()

    # bilhetes já reservados ou comprados pelo usuário nesta rifa
    current_count = (
        RaffleTicket.objects.filter(
            raffle=raffle,
            user=user,
            status__in=[
                RaffleTicket.Status.RESERVED,
                RaffleTicket.Status.PURCHASED,
            ],
        )
        .filter(
            Q(status=RaffleTicket.Status.PURCHASED)
            | Q(reserved_until__isnull=True)
            | Q(reserved_until__gt=now)
        )
        .select_for_update()
        .count()
    )

    if current_count + new_tickets_count > raffle.max_tickets_per_user:
        raise HttpError.bad_request(
            message="Usuário excedeu o limite de bilhetes para esta rifa",
            code="user_ticket_limit_exceeded",
            details={
                "raffle_id": str(raffle.pk),
                "user_id": getattr(user, "id", None),
                "current_tickets": current_count,
                "new_tickets": new_tickets_count,
                "max_tickets_per_user": raffle.max_tickets_per_user,
            },
        )


@transaction.atomic
def reserve_tickets_by_quantity(
    *,
    raffle: Raffle,
    user: AbstractBaseUser,
    order: Order,
    quantity: int,
    minutes_to_expire: int = DEFAULT_RESERVATION_MINUTES,
) -> list[RaffleTicket]:
    """
    Reserva uma quantidade de bilhetes disponiveis para um usuario e pedido.

    - Seleciona bilhetes disponiveis ou com reserva expirada, ordenados pelo numero;
    - Usa select_for_update (com skip_locked quando suportado) para evitar corrida;
    - Respeita max_tickets_per_user da rifa.
    """
    _ensure_raffle_is_active(raffle)

    if quantity <= 0:
        raise HttpError.bad_request(
            message="Quantidade de bilhetes deve ser maior que zero",
            code="invalid_ticket_quantity",
            details={"requested_quantity": quantity},
        )

    now = timezone.now()
    reserved_until = now + timedelta(minutes=minutes_to_expire)

    _validate_user_ticket_limit(
        raffle=raffle,
        user=user,
        new_tickets_count=quantity,
    )

    lock_kwargs: dict[str, bool] = {}
    connection = transaction.get_connection()
    if getattr(connection.features, "has_select_for_update_skip_locked", False):
        lock_kwargs["skip_locked"] = True

    tickets_qs = (
        RaffleTicket.objects.select_for_update(**lock_kwargs)
        .filter(raffle=raffle)
        .filter(
            Q(status=RaffleTicket.Status.AVAILABLE)
            | Q(
                status=RaffleTicket.Status.RESERVED,
                reserved_until__lte=now,
                purchased_at__isnull=True,
            )
        )
        .order_by("number")
    )

    tickets = list(tickets_qs[:quantity])

    if len(tickets) < quantity:
        raise HttpError.bad_request(
            message="Nao ha bilhetes suficientes disponiveis para esta rifa",
            code="not_enough_tickets_available",
            details={
                "raffle_id": str(raffle.pk),
                "requested_quantity": quantity,
                "available_quantity": len(tickets),
            },
        )

    for ticket in tickets:
        ticket.status = RaffleTicket.Status.RESERVED
        ticket.user = user
        ticket.order = order
        ticket.reserved_until = reserved_until
        ticket.purchased_at = None

    try:
        RaffleTicket.objects.bulk_update(
            tickets,
            fields=["status", "user", "order", "reserved_until", "purchased_at"],
            batch_size=100,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao reservar bilhetes",
            code="ticket_reservation_failed",
            details={
                "raffle_id": str(raffle.pk),
                "order_id": str(order.pk),
                "error": str(exc),
            },
        )

    return tickets


@transaction.atomic
def reserve_tickets(
    *,
    raffle: Raffle,
    user: AbstractBaseUser,
    order: Order,
    numbers: Sequence[int],
    minutes_to_expire: int = DEFAULT_RESERVATION_MINUTES,
) -> list[RaffleTicket]:
    """
    Reserva uma lista de números de bilhetes para um usuário e pedido.

    - Garante concorrência via select_for_update;
    - Valida se os números existem e estão disponíveis;
    - Respeita max_tickets_per_user da rifa;
    - Define reserved_until para controlar expiração da reserva.
    """
    _ensure_raffle_is_active(raffle)

    if not numbers:
        raise HttpError.bad_request(
            message="Nenhum número de bilhete informado para reserva",
            code="empty_ticket_numbers",
            details={},
        )

    unique_numbers = sorted(set(int(n) for n in numbers))

    # Valida limite por usuário
    _validate_user_ticket_limit(
        raffle=raffle,
        user=user,
        new_tickets_count=len(unique_numbers),
    )

    now = timezone.now()
    reserved_until = now + timedelta(minutes=minutes_to_expire)

    # Carrega os tickets com lock de linha
    tickets_qs = (
        RaffleTicket.objects.select_for_update()
        .filter(raffle=raffle, number__in=unique_numbers)
        .order_by("number")
    )

    tickets = list(tickets_qs)
    if len(tickets) != len(unique_numbers):
        existing_numbers = {t.number for t in tickets}
        missing = [n for n in unique_numbers if n not in existing_numbers]
        raise HttpError.bad_request(
            message="Alguns bilhetes não existem para esta rifa",
            code="ticket_numbers_not_found",
            details={
                "raffle_id": str(raffle.pk),
                "requested_numbers": unique_numbers,
                "missing_numbers": missing,
            },
        )

    # Verifica disponibilidade
    unavailable_numbers: list[int] = []
    for ticket in tickets:
        # Se já comprado, nunca pode ser reservado novamente
        if ticket.status == RaffleTicket.Status.PURCHASED:
            unavailable_numbers.append(ticket.number)
            continue

        # Se estiver reservado e ainda dentro do prazo, não está disponível
        if (
            ticket.status == RaffleTicket.Status.RESERVED
            and ticket.reserved_until
            and ticket.reserved_until > now
            and ticket.order_id != order.id
        ):
            unavailable_numbers.append(ticket.number)
            continue

    if unavailable_numbers:
        raise HttpError.bad_request(
            message="Alguns bilhetes não estão disponíveis para reserva",
            code="tickets_not_available",
            details={
                "raffle_id": str(raffle.pk),
                "requested_numbers": unique_numbers,
                "unavailable_numbers": unavailable_numbers,
            },
        )

    # Atualiza tickets para reservado
    for ticket in tickets:
        ticket.status = RaffleTicket.Status.RESERVED
        ticket.user = user
        ticket.order = order
        ticket.reserved_until = reserved_until
        # purchased_at permanece None até confirmação

    try:
        RaffleTicket.objects.bulk_update(
            tickets,
            fields=["status", "user", "order", "reserved_until"],
            batch_size=100,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao reservar bilhetes",
            code="ticket_reservation_failed",
            details={
                "raffle_id": str(raffle.pk),
                "order_id": str(order.pk),
                "error": str(exc),
            },
        )

    return tickets


@transaction.atomic
def confirm_tickets_purchase(*, order: Order) -> list[RaffleTicket]:
    """
    Marca todos os bilhetes vinculados ao pedido como comprados.

    Deve ser chamado quando o pagamento do pedido é confirmado.
    """
    now = timezone.now()

    tickets_qs = (
        RaffleTicket.objects.select_for_update()
        .filter(order=order)
        .order_by("number")
    )

    tickets = list(tickets_qs)
    if not tickets:
        raise HttpError.bad_request(
            message="Nenhum bilhete encontrado para este pedido",
            code="no_tickets_for_order",
            details={"order_id": str(order.pk)},
        )

    # Garante que todos estejam reservados antes de marcar como comprados
    invalid_status_numbers = [
        t.number
        for t in tickets
        if t.status != RaffleTicket.Status.RESERVED
    ]
    if invalid_status_numbers:
        raise HttpError.bad_request(
            message="Existem bilhetes com status inválido para confirmar compra",
            code="invalid_ticket_status_for_purchase",
            details={
                "order_id": str(order.pk),
                "invalid_codebers": invalid_status_numbers,
            },
        )

    for ticket in tickets:
        ticket.status = RaffleTicket.Status.PURCHASED
        ticket.purchased_at = ticket.purchased_at or now
        ticket.reserved_until = None

    try:
        RaffleTicket.objects.bulk_update(
            tickets,
            fields=["status", "purchased_at", "reserved_until"],
            batch_size=100,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao confirmar compra dos bilhetes",
            code="ticket_purchase_confirm_failed",
            details={"order_id": str(order.pk), "error": str(exc)},
        )

    return tickets


@transaction.atomic
def release_order_reservations(*, order: Order) -> int:
    """
    Libera os bilhetes reservados de um pedido (por exemplo, pedido cancelado/expirado).

    Apenas bilhetes em status RESERVED e ainda não comprados são liberados.
    Retorna a quantidade de bilhetes liberados.
    """
    tickets_qs = RaffleTicket.objects.select_for_update().filter(
        order=order,
        status=RaffleTicket.Status.RESERVED,
        purchased_at__isnull=True,
    )

    tickets = list(tickets_qs)
    if not tickets:
        return 0

    for ticket in tickets:
        ticket.status = RaffleTicket.Status.AVAILABLE
        ticket.user = None
        ticket.order = None
        ticket.reserved_until = None

    try:
        RaffleTicket.objects.bulk_update(
            tickets,
            fields=["status", "user", "order", "reserved_until"],
            batch_size=100,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao liberar bilhetes reservados do pedido",
            code="ticket_release_failed",
            details={"order_id": str(order.pk), "error": str(exc)},
        )

    return len(tickets)


@transaction.atomic
def release_expired_reservations_for_raffle(*, raffle: Raffle) -> int:
    """
    Libera reservas expiradas de uma rifa.

    Pode ser usado em um comando/cron para limpar reservas antigas.
    """
    now = timezone.now()

    tickets_qs = RaffleTicket.objects.select_for_update().filter(
        raffle=raffle,
        status=RaffleTicket.Status.RESERVED,
        reserved_until__isnull=False,
        reserved_until__lte=now,
        purchased_at__isnull=True,
    )

    tickets = list(tickets_qs)
    if not tickets:
        return 0

    for ticket in tickets:
        ticket.status = RaffleTicket.Status.AVAILABLE
        ticket.user = None
        ticket.order = None
        ticket.reserved_until = None

    try:
        RaffleTicket.objects.bulk_update(
            tickets,
            fields=["status", "user", "order", "reserved_until"],
            batch_size=100,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao liberar reservas expiradas da rifa",
            code="expired_reservations_release_failed",
            details={"raffle_id": str(raffle.pk), "error": str(exc)},
        )

    return len(tickets)
