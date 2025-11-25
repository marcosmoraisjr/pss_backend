from typing import Iterable, Optional
from django.db import transaction
from .models import Raffle, RaffleImage
from app_core.errors import HttpError 

MAX_IMAGES_PER_RAFFLE = 3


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


def _validate_raffle_values(
    *,
    ticket_price: int,
    max_tickets: int,
    max_tickets_per_user: int,
    status: str,
) -> None:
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

    if max_tickets_per_user <= 0:
        raise HttpError.bad_request(
            message="O máximo de bilhetes por usuário deve ser maior que zero",
            code="invalid_max_tickets_per_user",
            details={"max_tickets_per_user": max_tickets_per_user},
        )

    if max_tickets_per_user > max_tickets:
        raise HttpError.bad_request(
            message="Máximo de bilhetes por usuário não pode ser maior que o total de bilhetes",
            code="max_tickets_per_user_greater_than_max_tickets",
            details={
                "max_tickets_per_user": max_tickets_per_user,
                "max_tickets": max_tickets,
            },
        )

    _validate_raffle_status(status)

def list_raffles(*, status: Optional[str] = None) -> Iterable[Raffle]:
    qs = Raffle.objects.all()

    if status is not None:
        _validate_raffle_status(status)
        qs = qs.filter(status=status)

    return qs


def get_raffle_by_id(raffle_id: str) -> Raffle:
    try:
        return Raffle.objects.get(pk=raffle_id)
    except Raffle.DoesNotExist:
        raise HttpError.not_found(
            message="Rifa não encontrada",
            code="raffle_not_found",
            details={"raffle_id": raffle_id},
        )


def get_raffle_by_slug(slug: str) -> Raffle:
    try:
        return Raffle.objects.get(slug=slug)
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
    max_tickets_per_user: int,
    status: str,
) -> Raffle:
    _validate_raffle_values(
        ticket_price=ticket_price,
        max_tickets=max_tickets,
        max_tickets_per_user=max_tickets_per_user,
        status=status,
    )

    try:
        raffle = Raffle.objects.create(
            title=title,
            description=description,
            ticket_price=ticket_price,
            max_tickets=max_tickets,
            max_tickets_per_user=max_tickets_per_user,
            status=status,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao criar rifa",
            code="raffle_create_failed",
            details={"error": str(exc)},
        )

    return raffle


@transaction.atomic
def update_raffle(
    raffle: Raffle,
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    ticket_price: Optional[int] = None,
    max_tickets: Optional[int] = None,
    max_tickets_per_user: Optional[int] = None,
    status: Optional[str] = None,
) -> Raffle:
    final_ticket_price = (
        ticket_price if ticket_price is not None else raffle.ticket_price
    )
    final_max_tickets = (
        max_tickets if max_tickets is not None else raffle.max_tickets
    )
    final_max_per_user = (
        max_tickets_per_user
        if max_tickets_per_user is not None
        else raffle.max_tickets_per_user
    )
    final_status = status if status is not None else raffle.status

    _validate_raffle_values(
        ticket_price=final_ticket_price,
        max_tickets=final_max_tickets,
        max_tickets_per_user=final_max_per_user,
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

    return raffle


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


def list_raffle_images(*, raffle: Raffle) -> Iterable[RaffleImage]:
    return raffle.images.all().order_by("created_at")

@transaction.atomic
def add_image_to_raffle(
    *,
    raffle: Raffle,
    image,
    is_cover: bool = False,
) -> RaffleImage:
    current_count = raffle.images.count()
    if current_count >= MAX_IMAGES_PER_RAFFLE:
        raise HttpError.bad_request(
            message=f"Uma rifa pode ter no máximo {MAX_IMAGES_PER_RAFFLE} imagens.",
            code="max_raffle_images_reached",
            details={
                "raffle_id": str(raffle.pk),
                "max_images": MAX_IMAGES_PER_RAFFLE,
                "current_count": current_count,
            },
        )

    try:
        raffle_image = RaffleImage.objects.create(
            raffle=raffle,
            image=image,
            is_cover=is_cover,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao adicionar imagem da rifa",
            code="raffle_image_create_failed",
            details={"error": str(exc)},
        )

    return raffle_image

@transaction.atomic
def delete_raffle_image(raffle_image: RaffleImage) -> None:
    try:
        raffle_image.delete()
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao excluir imagem da rifa",
            code="raffle_image_delete_failed",
            details={"error": str(exc), "image_id": str(raffle_image.pk)},
        )
        
def get_raffle_image_by_id(*, raffle: Raffle, image_id: str) -> RaffleImage:
    try:
        return RaffleImage.objects.get(pk=image_id, raffle=raffle)
    except RaffleImage.DoesNotExist:
        raise HttpError.not_found(
            message="Imagem da rifa não encontrada",
            code="raffle_image_not_found",
            details={"raffle_id": str(raffle.pk), "image_id": image_id},
        )
        