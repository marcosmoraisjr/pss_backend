# app_checkout/services/checkout_services.py

from datetime import timedelta
from typing import TYPE_CHECKING, Iterable, Optional

from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from app_core.errors import HttpError
from app_checkout.models import Checkout
from app_raffles.models import Raffle, RaffleTicket
from app_orders.models import Order

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractUser


DEFAULT_CHECKOUT_EXPIRATION_MINUTES = 15
TICKET_ID_CODE_SEQUENCE = "app_raffles_tickets_id_code_seq"


def _get_next_id_codes(count: int) -> list[int]:
    """
    Busca os próximos N valores da sequence de id_code para RaffleTicket.
    Necessário porque bulk_create não usa os defaults do banco.
    """
    if count <= 0:
        return []

    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT nextval('{TICKET_ID_CODE_SEQUENCE}') FROM generate_series(1, %s)",
            [count],
        )
        return [row[0] for row in cursor.fetchall()]


def _get_valid_checkout_status() -> set[str]:
    return {choice[0] for choice in Checkout.Status.choices}


def _validate_checkout_status(status: str) -> None:
    valid_status = _get_valid_checkout_status()
    if status not in valid_status:
        raise HttpError.bad_request(
            message="Status de checkout inválido",
            code="invalid_checkout_status",
            details={
                "status": status,
                "allowed": list(valid_status),
            },
        )


def _ensure_raffle_is_active(raffle: Raffle) -> None:
    if raffle.status != Raffle.Status.ACTIVE:
        raise HttpError.bad_request(
            message="Apenas rifas ativas permitem reserva de bilhetes",
            code="raffle_not_active",
            details={
                "raffle_id": str(raffle.pk),
                "raffle_status": raffle.status,
            },
        )


def _validate_user_ticket_limit(
    *,
    raffle: Raffle,
    user: "AbstractUser",
    new_tickets_count: int,
) -> None:
    """Valida se o usuário não excede o limite de bilhetes por rifa."""
    if raffle.max_tickets_per_user is None:
        return

    now = timezone.now()

    # Bilhetes já comprados pelo usuário nesta rifa
    purchased_count = RaffleTicket.objects.filter(
        raffle=raffle,
        user=user,
        status=RaffleTicket.Status.PURCHASED,
    ).count()

    # Bilhetes reservados em checkouts ativos do usuário nesta rifa
    active_checkout_tickets = RaffleTicket.objects.filter(
        raffle=raffle,
        user=user,
        status=RaffleTicket.Status.RESERVED,
        checkout__status=Checkout.Status.PENDING,
        checkout__expires_at__gt=now,
    ).count()

    current_count = purchased_count + active_checkout_tickets

    if current_count + new_tickets_count > raffle.max_tickets_per_user:
        raise HttpError.bad_request(
            message="Usuário excedeu o limite de bilhetes para esta rifa",
            code="user_ticket_limit_exceeded",
            details={
                "raffle_id": str(raffle.pk),
                "user_id": str(user.id),
                "current_tickets": current_count,
                "new_tickets": new_tickets_count,
                "max_tickets_per_user": raffle.max_tickets_per_user,
            },
        )


def list_checkouts(
    *,
    user: Optional["AbstractUser"] = None,
    raffle: Optional[Raffle] = None,
    status: Optional[str] = None,
) -> Iterable[Checkout]:
    """Lista checkouts, opcionalmente filtrados por usuário, rifa e/ou status."""
    qs = (
        Checkout.objects.all()
        .select_related("raffle")
        .prefetch_related("tickets", "raffle__images")
    )

    if user is not None:
        qs = qs.filter(user=user)

    if raffle is not None:
        qs = qs.filter(raffle=raffle)

    if status is not None:
        _validate_checkout_status(status)
        qs = qs.filter(status=status)

    return qs


def get_checkout_by_id(
    checkout_id: str,
    *,
    user: Optional["AbstractUser"] = None,
) -> Checkout:
    """Busca um checkout pelo ID."""
    try:
        qs = (
            Checkout.objects
            .select_related("raffle")
            .prefetch_related("tickets", "raffle__images")
        )
        if user is not None:
            return qs.get(pk=checkout_id, user=user)
        return qs.get(pk=checkout_id)
    except Checkout.DoesNotExist:
        raise HttpError.not_found(
            message="Checkout não encontrado",
            code="checkout_not_found",
            details={"checkout_id": checkout_id},
        )


@transaction.atomic
def create_checkout(
    *,
    raffle: Raffle,
    tickets_quantity: int,
    user: "AbstractUser",
    minutes_to_expire: int = DEFAULT_CHECKOUT_EXPIRATION_MINUTES,
) -> Checkout:
    """
    Cria um novo checkout e reserva os bilhetes.

    Bilhetes são criados sob demanda (não pré-criados):
    - Reutiliza bilhetes disponíveis ou com reserva expirada
    - Cria novos bilhetes se necessário (até max_tickets)
    """
    _ensure_raffle_is_active(raffle)

    if tickets_quantity <= 0:
        raise HttpError.bad_request(
            message="Quantidade de bilhetes deve ser maior que zero",
            code="invalid_ticket_quantity",
            details={"tickets_quantity": tickets_quantity},
        )

    # Valida limite de bilhetes por usuário
    _validate_user_ticket_limit(
        raffle=raffle,
        user=user,
        new_tickets_count=tickets_quantity,
    )

    now = timezone.now()
    expires_at = now + timedelta(minutes=minutes_to_expire)
    total_amount = raffle.ticket_price * tickets_quantity

    # 1. Busca bilhetes reutilizáveis (disponíveis ou com reserva expirada)
    reusable_qs = (
        RaffleTicket.objects.select_for_update(skip_locked=True)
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
    reusable_tickets = list(reusable_qs[:tickets_quantity])
    reusable_count = len(reusable_tickets)

    # 2. Quantos bilhetes novos precisamos criar?
    new_tickets_needed = tickets_quantity - reusable_count

    if new_tickets_needed > 0:
        # Conta bilhetes que já existem e não podem ser reutilizados
        # (reservados ativos ou comprados)
        occupied_count = RaffleTicket.objects.filter(
            raffle=raffle
        ).exclude(
            Q(status=RaffleTicket.Status.AVAILABLE)
            | Q(
                status=RaffleTicket.Status.RESERVED,
                reserved_until__lte=now,
                purchased_at__isnull=True,
            )
        ).count()

        # Total de bilhetes que teremos após criar os novos
        total_after = occupied_count + reusable_count + new_tickets_needed

        if total_after > raffle.max_tickets:
            available_to_create = raffle.max_tickets - occupied_count - reusable_count
            raise HttpError.bad_request(
                message="Não há bilhetes suficientes disponíveis para esta rifa",
                code="not_enough_tickets_available",
                details={
                    "raffle_id": str(raffle.pk),
                    "requested_quantity": tickets_quantity,
                    "available_quantity": reusable_count + max(0, available_to_create),
                },
            )

        # Busca os números já usados para gerar novos únicos
        used_numbers = set(
            RaffleTicket.objects.filter(raffle=raffle).values_list("number", flat=True)
        )

        # Gera números sequenciais disponíveis (1 até max_tickets)
        new_numbers = []
        for num in range(1, raffle.max_tickets + 1):
            if num not in used_numbers:
                new_numbers.append(num)
                if len(new_numbers) >= new_tickets_needed:
                    break

    # 3. Cria o checkout
    checkout = Checkout.objects.create(
        user=user,
        raffle=raffle,
        status=Checkout.Status.PENDING,
        tickets_quantity=tickets_quantity,
        total_amount=total_amount,
        expires_at=expires_at,
    )

    # 4. Atualiza bilhetes reutilizáveis
    for ticket in reusable_tickets:
        ticket.status = RaffleTicket.Status.RESERVED
        ticket.user = user
        ticket.checkout = checkout
        ticket.reserved_until = expires_at
        ticket.purchased_at = None
        ticket.order = None

    if reusable_tickets:
        try:
            RaffleTicket.objects.bulk_update(
                reusable_tickets,
                fields=["status", "user", "checkout", "reserved_until", "purchased_at", "order"],
                batch_size=100,
            )
        except Exception as exc:
            raise HttpError.internal(
                message="Erro ao reservar bilhetes existentes",
                code="ticket_reservation_failed",
                details={
                    "raffle_id": str(raffle.pk),
                    "checkout_id": str(checkout.pk),
                    "error": str(exc),
                },
            )

    # 5. Cria novos bilhetes se necessário
    if new_tickets_needed > 0:
        # Busca os próximos id_codes da sequence (bulk_create não usa defaults do banco)
        id_codes = _get_next_id_codes(new_tickets_needed)

        new_tickets = [
            RaffleTicket(
                raffle=raffle,
                number=num,
                id_code=id_code,
                status=RaffleTicket.Status.RESERVED,
                user=user,
                checkout=checkout,
                reserved_until=expires_at,
            )
            for num, id_code in zip(new_numbers, id_codes)
        ]

        try:
            RaffleTicket.objects.bulk_create(new_tickets, batch_size=100)
        except Exception as exc:
            raise HttpError.internal(
                message="Erro ao criar novos bilhetes",
                code="ticket_creation_failed",
                details={
                    "raffle_id": str(raffle.pk),
                    "checkout_id": str(checkout.pk),
                    "error": str(exc),
                },
            )

    return checkout


@transaction.atomic
def confirm_checkout(
    checkout: Checkout,
    *,
    seller_commission_percent=None,
    seller_commission_amount: int = 0,
) -> Checkout:
    """
    Confirma o checkout, criando o Order e marcando os bilhetes como comprados.

    - Valida se o checkout está pendente e não expirou
    - Cria o Order
    - Marca os bilhetes como PURCHASED
    - Atualiza o checkout para COMPLETED
    """
    now = timezone.now()

    if checkout.status != Checkout.Status.PENDING:
        raise HttpError.bad_request(
            message="Apenas checkouts pendentes podem ser confirmados",
            code="checkout_not_pending",
            details={
                "checkout_id": str(checkout.pk),
                "status": checkout.status,
            },
        )

    if checkout.expires_at <= now:
        # Marca como expirado e libera os tickets
        _expire_checkout_internal(checkout)
        raise HttpError.bad_request(
            message="O checkout expirou",
            code="checkout_expired",
            details={
                "checkout_id": str(checkout.pk),
                "expires_at": str(checkout.expires_at),
            },
        )

    # Cria o Order
    order = Order.objects.create(
        user=checkout.user,
        raffle=checkout.raffle,
        status=Order.Status.PAID,
        total_amount=checkout.total_amount,
        seller_commission_percent=seller_commission_percent,
        seller_commission_amount=seller_commission_amount,
        paid_at=now,
    )

    # Busca os tickets do checkout com lock
    tickets = list(
        RaffleTicket.objects.select_for_update()
        .filter(checkout=checkout)
        .order_by("number")
    )

    if not tickets:
        raise HttpError.bad_request(
            message="Nenhum bilhete encontrado para este checkout",
            code="no_tickets_for_checkout",
            details={"checkout_id": str(checkout.pk)},
        )

    # Atualiza os tickets para PURCHASED
    for ticket in tickets:
        ticket.status = RaffleTicket.Status.PURCHASED
        ticket.order = order
        ticket.purchased_at = now
        ticket.reserved_until = None
        # Mantém o checkout para histórico

    try:
        RaffleTicket.objects.bulk_update(
            tickets,
            fields=["status", "order", "purchased_at", "reserved_until"],
            batch_size=100,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao confirmar compra dos bilhetes",
            code="ticket_purchase_confirm_failed",
            details={
                "checkout_id": str(checkout.pk),
                "error": str(exc),
            },
        )

    # Atualiza o checkout
    checkout.status = Checkout.Status.COMPLETED
    checkout.order = order
    checkout.completed_at = now
    checkout.save()

    return checkout


def _expire_checkout_internal(checkout: Checkout) -> None:
    """Marca o checkout como expirado e libera os bilhetes (uso interno)."""
    tickets = list(
        RaffleTicket.objects.select_for_update()
        .filter(checkout=checkout, status=RaffleTicket.Status.RESERVED)
    )

    for ticket in tickets:
        ticket.status = RaffleTicket.Status.AVAILABLE
        ticket.user = None
        ticket.checkout = None
        ticket.reserved_until = None
        ticket.order = None

    if tickets:
        RaffleTicket.objects.bulk_update(
            tickets,
            fields=["status", "user", "checkout", "reserved_until", "order"],
            batch_size=100,
        )

    checkout.status = Checkout.Status.EXPIRED
    checkout.save()


@transaction.atomic
def cancel_checkout(checkout: Checkout) -> Checkout:
    """
    Cancela um checkout pendente e libera os bilhetes.
    """
    if checkout.status != Checkout.Status.PENDING:
        raise HttpError.bad_request(
            message="Apenas checkouts pendentes podem ser cancelados",
            code="checkout_not_pending",
            details={
                "checkout_id": str(checkout.pk),
                "status": checkout.status,
            },
        )

    # Libera os tickets
    tickets = list(
        RaffleTicket.objects.select_for_update()
        .filter(checkout=checkout, status=RaffleTicket.Status.RESERVED)
    )

    for ticket in tickets:
        ticket.status = RaffleTicket.Status.AVAILABLE
        ticket.user = None
        ticket.checkout = None
        ticket.reserved_until = None
        ticket.order = None

    if tickets:
        try:
            RaffleTicket.objects.bulk_update(
                tickets,
                fields=["status", "user", "checkout", "reserved_until", "order"],
                batch_size=100,
            )
        except Exception as exc:
            raise HttpError.internal(
                message="Erro ao liberar bilhetes do checkout",
                code="ticket_release_failed",
                details={
                    "checkout_id": str(checkout.pk),
                    "error": str(exc),
                },
            )

    checkout.status = Checkout.Status.CANCELED
    checkout.save()

    return checkout


@transaction.atomic
def expire_checkout(checkout: Checkout) -> Checkout:
    """
    Marca um checkout como expirado e libera os bilhetes.
    """
    if checkout.status != Checkout.Status.PENDING:
        raise HttpError.bad_request(
            message="Apenas checkouts pendentes podem ser expirados",
            code="checkout_not_pending",
            details={
                "checkout_id": str(checkout.pk),
                "status": checkout.status,
            },
        )

    _expire_checkout_internal(checkout)
    return checkout


@transaction.atomic
def release_expired_checkouts(*, raffle: Optional[Raffle] = None) -> int:
    """
    Libera todos os checkouts expirados (e seus bilhetes).

    Pode ser usado em um comando/cron para limpar reservas antigas.
    Retorna a quantidade de checkouts expirados.
    """
    now = timezone.now()

    qs = Checkout.objects.select_for_update().filter(
        status=Checkout.Status.PENDING,
        expires_at__lte=now,
    )

    if raffle is not None:
        qs = qs.filter(raffle=raffle)

    checkouts = list(qs)
    count = 0

    for checkout in checkouts:
        _expire_checkout_internal(checkout)
        count += 1

    return count
