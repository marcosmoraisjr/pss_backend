# app_raffles/services/raffle_images_services.py
from typing import Iterable
from django.db import transaction
from app_raffles.models import Raffle, RaffleImage
from app_core.errors import HttpError 

MAX_IMAGES_PER_RAFFLE = 3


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
        