# app_raffles/services/raffle_sellers_services.py
from decimal import Decimal
from typing import Iterable, Optional
from uuid import UUID

from django.db import transaction, IntegrityError

from app_core.errors import HttpError
from app_raffles.models import Raffle
from app_raffles.models import RaffleSeller
from django.contrib.auth import get_user_model

User = get_user_model()


def _validate_commission_values(
    *,
    commission_percent: Decimal,
    commission_fixed: Optional[int] = None,
) -> None:
    if commission_percent is None:
        raise HttpError.bad_request(
            message="Percentual de comissão é obrigatório",
            code="commission_percent_required",
            details={"commission_percent": commission_percent},
        )

    if commission_percent <= 0 or commission_percent > 100:
        raise HttpError.bad_request(
            message="Percentual de comissão deve ser maior que 0 e no máximo 100",
            code="invalid_commission_percent",
            details={"commission_percent": str(commission_percent)},
        )

    if commission_fixed is not None and commission_fixed < 0:
        raise HttpError.bad_request(
            message="Comissão fixa não pode ser negativa",
            code="invalid_commission_fixed",
            details={"commission_fixed": commission_fixed},
        )


def list_seller_links(
    *,
    raffle: Optional[Raffle] = None,
    user: Optional[User] = None, # type: ignore
) -> Iterable[RaffleSeller]:
    qs = RaffleSeller.objects.select_related("raffle", "user").all()

    if raffle is not None:
        qs = qs.filter(raffle=raffle)

    if user is not None:
        qs = qs.filter(user=user)

    return qs

def get_seller_link_by_id(
    *,
    raffle: Raffle,
    link_id: UUID | str,
) -> RaffleSeller:
    try:
        return RaffleSeller.objects.select_related("raffle", "user").get(
            pk=link_id,
            raffle=raffle,
        )
    except RaffleSeller.DoesNotExist:
        raise HttpError.not_found(
            message="Link de vendedor não encontrado",
            code="raffle_seller_link_not_found",
            details={"link_id": str(link_id), "raffle_id": str(raffle.pk)},
        )


def get_seller_link_by_code(*, link_code: str) -> RaffleSeller:
    try:
        return RaffleSeller.objects.select_related("raffle", "user").get(
            link_code=link_code
        )
    except RaffleSeller.DoesNotExist:
        raise HttpError.not_found(
            message="Link de vendedor não encontrado",
            code="raffle_seller_link_not_found",
            details={"link_code": link_code},
        )


@transaction.atomic
def create_seller_link(
    *,
    raffle: Raffle,
    user: User, # type: ignore
    commission_percent: Decimal,
    commission_fixed: Optional[int] = None,
) -> RaffleSeller:
    _validate_commission_values(
        commission_percent=commission_percent,
        commission_fixed=commission_fixed,
    )

    try:
        link = RaffleSeller.objects.create(
            raffle=raffle,
            user=user,
            commission_percent=commission_percent,
            commission_fixed=commission_fixed,
        )
    except IntegrityError as exc:
        raise HttpError.bad_request(
            message="Já existe um link de vendedor para essa rifa e usuário",
            code="raffle_seller_link_already_exists",
            details={
                "raffle_id": str(raffle.pk),
                "user_id": str(user.pk),
                "error": str(exc),
            },
        )
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao criar link de vendedor da rifa",
            code="raffle_seller_link_create_failed",
            details={"error": str(exc)},
        )

    return link


@transaction.atomic
def delete_seller_link(link: RaffleSeller) -> None:
    try:
        link.delete()
    except Exception as exc:
        raise HttpError.internal(
            message="Erro ao excluir link de vendedor da rifa",
            code="raffle_seller_link_delete_failed",
            details={"error": str(exc), "link_id": str(link.pk)},
        )
