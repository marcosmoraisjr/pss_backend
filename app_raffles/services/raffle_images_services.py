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
    """
    Adiciona imagem à rifa:
    - Limita a 3 imagens (MAX_IMAGES_PER_RAFFLE).
    - Redimensiona para largura máxima 800px mantendo proporção.
    - Converte para PNG e renomeia para raffle_{id}-{n}.png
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

    # nome sequencial: próximo número (1..N)
    next_number = current_count + 1
    filename = f"raffle_{raffle.id}-{next_number}.png"

    # tentativa de importar Pillow e utilitários do Django
    try:
        from PIL import Image
        import io
        from django.core.files.base import ContentFile
    except Exception as exc:
        raise HttpError.internal(
            message="Biblioteca Pillow não disponível para processar imagens.",
            code="pillow_missing",
            details={"error": str(exc)},
        )

    try:
        # image pode ser InMemoryUploadedFile, FieldFile, etc.
        img = Image.open(image)
        # converte para modo que preserve alfa se existir, mas permita salvar como PNG
        if img.mode not in ("RGBA", "RGB"):
            img = img.convert("RGBA")

        width, height = img.size
        if width > 800:
            new_height = int((800 / width) * height)
            img = img.resize((800, new_height), Image.LANCZOS)

        # salvar em PNG (padroniza)
        buffer = io.BytesIO()
        # se tiver transparência, mantemos RGBA; salvamos como PNG
        img.save(buffer, format="PNG", optimize=True)
        buffer.seek(0)
        django_file = ContentFile(buffer.read(), filename)

    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao processar a imagem enviada.",
            code="raffle_image_process_failed",
            details={"error": str(exc)},
        )

    # salvar no model
    try:
        raffle_image = RaffleImage.objects.create(
            raffle=raffle,
            image=django_file,
            is_cover=is_cover,
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao salvar imagem da rifa",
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
