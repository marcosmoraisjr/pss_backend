# app_raffles/services/raffle_images_services.py
from typing import Iterable
from django.db import transaction
from django.core.files.base import ContentFile
from app_raffles.models import Raffle, RaffleImage
from app_core.errors import HttpError

import io
import os
from PIL import Image
from django.db import IntegrityError
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

MAX_IMAGES_PER_RAFFLE = 3

# lock simples em memória para evitar reentrância/loop de sinal
_RENAMING_LOCK: set[str] = set()


def list_raffle_images(*, raffle: Raffle) -> Iterable[RaffleImage]:
    return raffle.images.all().order_by("created_at")


def _short_raffle_id(raffle: Raffle) -> str:
    """
    Gera o identificador curto pedido: 3 primeiros caracteres + 3 últimos caracteres,
    no formato "<prefix>_<suffix>".
    Ex.: c422...f944 -> "c42_944"
    """
    raffle_id = str(raffle.pk)
    prefix = raffle_id[:3]
    suffix = raffle_id[-3:]
    return f"{prefix}_{suffix}"


def get_next_image_name(raffle: Raffle) -> str:
    """
    Retorna o caminho relativo/planned filename que será usado para a próxima imagem,
    sem gravar nada. Útil para exibir ao usuário ANTES do upload.
    Formato retornado: "<base_dir>/raffle_<short_id>_<NN>.png"
    """
    existing = list(raffle.images.all().order_by("created_at"))
    raffle_key = str(raffle.pk)
    short_id = _short_raffle_id(raffle)
    next_number = len(existing) + 1
    new_basename = f"raffle_{short_id}_{next_number:02d}.png"
    if existing:
        base_dir = os.path.dirname(existing[0].image.name or "")
    else:
        base_dir = f"raffles/{raffle_key}"
    return f"{base_dir}/{new_basename}" if base_dir else new_basename


def ensure_sequential_names(raffle: Raffle) -> None:
    """
    Garante que todas as imagens da rifa estejam nomeadas como:
      <base_dir>/raffle_<short_id>_NN.png  (NN = 01,02,...)

    Implementação segura quanto a storage:
    - se existir storage (normalmente sempre), usa storage.save(path, content) e atribui rimg.image.name = saved_name
      para evitar que FieldFile.prepend/duplique upload_to.
    - se não houver storage, usa rimg.image.save(basename, content, save=False).
    Usa _RENAMING_LOCK para evitar recursion.
    """
    raffle_key = str(raffle.pk)
    if raffle_key in _RENAMING_LOCK:
        return

    _RENAMING_LOCK.add(raffle_key)
    try:
        existing = list(raffle.images.all().order_by("created_at"))
        short_id = _short_raffle_id(raffle)

        # define storage e base_dir (pasta onde salvar)
        if existing:
            storage = existing[0].image.storage
            base_dir = os.path.dirname(existing[0].image.name or "")
        else:
            storage = None
            base_dir = f"raffles/{raffle_key}"

        for idx, rimg in enumerate(existing, start=1):
            new_basename = f"raffle_{short_id}_{idx:02d}.png"
            # path relativo esperado
            new_relpath = f"{base_dir}/{new_basename}" if base_dir else new_basename

            old_name = rimg.image.name or ""

            try:
                # lê conteúdo do arquivo atual
                try:
                    if storage and old_name:
                        with storage.open(old_name, "rb") as f:
                            content = f.read()
                    else:
                        content = rimg.image.read()
                except Exception:
                    content = rimg.image.read()

                if storage:
                    # apaga target se já existir (evita que storage adicione sufixo)
                    if storage.exists(new_relpath):
                        try:
                            storage.delete(new_relpath)
                        except Exception:
                            pass
                    # salva no storage com caminho relativo/new_relpath
                    saved_name = storage.save(new_relpath, ContentFile(content))
                    # deleta antigo se diferente
                    if old_name and old_name != saved_name:
                        try:
                            storage.delete(old_name)
                        except Exception:
                            pass
                    # atualiza referência no model sem usar FieldFile.save para evitar re-prefix
                    rimg.image.name = saved_name
                    rimg.save(update_fields=["image"])
                else:
                    # caso storage não conhecido (situação rara), use FieldFile.save que usa upload_to
                    # e renomeia para o basename (deixa upload_to tratar pasta)
                    rimg.image.save(new_basename, ContentFile(content), save=False)
                    rimg.save(update_fields=["image"])

            except Exception as exc:
                # Se falhar em uma imagem, interrompe com HttpError detalhado
                raise HttpError.internal(
                    message="Erro ao renomear imagens da rifa.",
                    code="raffle_image_ensure_name_failed",
                    details={"error": str(exc), "raffle_id": raffle_key, "image_old": old_name},
                )
    finally:
        _RENAMING_LOCK.discard(raffle_key)


@transaction.atomic
def add_image_to_raffle(
    *,
    raffle: Raffle,
    image,
    is_cover: bool = False,
) -> RaffleImage:
    """
    - Limita a MAX_IMAGES_PER_RAFFLE imagens
    - Garante sequência de nomes nas imagens existentes (ensure_sequential_names)
    - Processa a nova imagem (resize largura max 800px, convert PNG)
    - Se is_cover=True, desmarca qualquer cover existente antes de criar a nova
    - Salva a nova imagem como raffle_<short_id>_NN.png (próximo número) na mesma pasta
    - Define raffle_image.assigned_name com o caminho final salvo (útil para exibir na view)
    Tudo dentro de transação atômica.
    """

    # ----- Verifica limite -----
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

    # Renomeia imagens existentes para garantir sequência antes de inserir a nova
    ensure_sequential_names(raffle)

    # recalcula após renomeação
    current_count = raffle.images.count()
    next_number = current_count + 1
    raffle_key = str(raffle.pk)
    short_id = _short_raffle_id(raffle)
    new_basename = f"raffle_{short_id}_{next_number:02d}.png"

    # decide pasta: use a pasta da primeira imagem se existir, senão uma por raffle id
    existing = list(raffle.images.all().order_by("created_at"))
    storage = existing[0].image.storage if existing else None
    base_dir = os.path.dirname(existing[0].image.name) if existing else f"raffles/{raffle_key}"
    filename = f"{base_dir}/{new_basename}" if base_dir else new_basename

    # ----- Processamento da nova imagem -----
    try:
        img = Image.open(image)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA")

        width, height = img.size
        if width > 800:
            new_height = int((800 / width) * height)
            img = img.resize((800, new_height), Image.LANCZOS)

        buffer = io.BytesIO()
        img.save(buffer, format="PNG", optimize=True)
        buffer.seek(0)
        django_file = ContentFile(buffer.read(), name=new_basename)
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao processar a imagem enviada.",
            code="raffle_image_process_failed",
            details={"error": str(exc)},
        )

    # ----- Antes de criar: se for cover, desmarca cover existente (dentro da transação) -----
    try:
        if is_cover:
            # desmarca qualquer cover anterior (UPDATE em massa)
            RaffleImage.objects.filter(raffle=raffle, is_cover=True).update(is_cover=False)
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao atualizar imagens cover existentes.",
            code="raffle_image_unset_cover_failed",
            details={"error": str(exc)},
        )

    # ----- Salvando a nova imagem na pasta escolhida -----
    try:
        if storage is not None:
            # se já existir arquivo com mesmo nome, apaga para evitar que storage gere sufixo
            if storage.exists(filename):
                try:
                    storage.delete(filename)
                except Exception:
                    pass
            saved_name = storage.save(filename, django_file)
            raffle_image = RaffleImage.objects.create(
                raffle=raffle,
                image=saved_name,  # aceita string path
                is_cover=is_cover,
            )
            # expose assigned_name for UI/use in views
            raffle_image.assigned_name = saved_name
        else:
            raffle_image = RaffleImage.objects.create(
                raffle=raffle,
                image=django_file,
                is_cover=is_cover,
            )
            raffle_image.assigned_name = raffle_image.image.name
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

    # garantimos novamente a sequência pós-criação (proteção extra)
    ensure_sequential_names(raffle)

    return raffle_image


@transaction.atomic
def delete_raffle_image(raffle_image: RaffleImage) -> None:
    try:
        raffle = raffle_image.raffle
        raffle_image.delete()
        # após exclusão, reindexar nomes
        ensure_sequential_names(raffle)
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


# -------------------------
# Signals: garante renomeação quando admin / forms cria/atualiza/exclui imagens
# -------------------------
@receiver(post_save, sender=RaffleImage)
def _raffle_image_post_save(sender, instance: RaffleImage, created, **kwargs):
    """
    Sempre que um RaffleImage for salvo (admin incluso), reindexa as imagens da rifa.
    Usa lock para evitar loop.
    """
    try:
        ensure_sequential_names(instance.raffle)
    except HttpError:
        # não propaga HttpError via sinal (causaria erro no admin); log seria ideal
        pass
    except Exception:
        pass


@receiver(post_delete, sender=RaffleImage)
def _raffle_image_post_delete(sender, instance: RaffleImage, **kwargs):
    """
    Após exclusão, reindexa as imagens da rifa.
    """
    try:
        raffle = instance.raffle
        ensure_sequential_names(raffle)
    except HttpError:
        pass
    except Exception:
        pass
