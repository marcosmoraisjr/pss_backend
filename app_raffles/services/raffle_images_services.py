# app_raffles/services/raffle_images_services.py
from typing import Iterable
from django.db import transaction
from app_raffles.models import Raffle, RaffleImage
from app_core.errors import HttpError

import io
from PIL import Image
from django.db import IntegrityError

MAX_IMAGES_PER_RAFFLE = 3


def list_raffle_images(*, raffle: Raffle) -> Iterable[RaffleImage]:
    return raffle.images.all().order_by("created_at")


def _process_image(image_file) -> tuple[bytes, str]:
    """
    Processa a imagem: redimensiona se necessário e converte para PNG.
    Retorna os bytes da imagem e o content_type.
    """
    try:
        img = Image.open(image_file)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA")

        width, height = img.size
        if width > 800:
            new_height = int((800 / width) * height)
            img = img.resize((800, new_height), Image.LANCZOS)

        buffer = io.BytesIO()
        img.save(buffer, format="PNG", optimize=True)
        buffer.seek(0)
        return buffer.read(), "image/png"
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao processar a imagem enviada.",
            code="raffle_image_process_failed",
            details={"error": str(exc)},
        )


@transaction.atomic
def add_image_to_raffle(
    *,
    raffle: Raffle,
    image,
    is_cover: bool = False,
) -> RaffleImage:
    """
    Adiciona uma imagem à rifa, salvando os dados diretamente no banco.
    - Limita a MAX_IMAGES_PER_RAFFLE imagens
    - Processa a imagem (resize largura max 800px, convert PNG)
    - Se is_cover=True, desmarca qualquer cover existente
    """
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

    image_data, content_type = _process_image(image)

    try:
        if is_cover:
            RaffleImage.objects.filter(raffle=raffle, is_cover=True).update(is_cover=False)
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao atualizar imagens cover existentes.",
            code="raffle_image_unset_cover_failed",
            details={"error": str(exc)},
        )

    try:
        raffle_image = RaffleImage.objects.create(
            raffle=raffle,
            image_data=image_data,
            content_type=content_type,
            is_cover=is_cover,
        )
    except IntegrityError as exc:
        raise HttpError.internal(
            message="Violação de integridade ao salvar imagem (cover único).",
            code="raffle_image_integrity_error",
            details={"error": str(exc)},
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


def get_image_data(raffle_image: RaffleImage) -> tuple[bytes, str]:
    """
    Retorna os dados binários da imagem e o content_type.
    """
    return bytes(raffle_image.image_data), raffle_image.content_type
