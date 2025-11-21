from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from django.core.paginator import Paginator
from django.db import models
from django.db.models import QuerySet

from app_core.types.pagination import PaginationInfo, PaginatedResponse
from app_tickets.services import annotate_raffles_with_available_tickets

if TYPE_CHECKING:
    from .models import Raffle


class RaffleManager(models.Manager["Raffle"]):

    def get_queryset(self) -> QuerySet["Raffle"]:
        return super().get_queryset()

    def with_available_tickets(self) -> QuerySet["Raffle"]:
        qs: QuerySet["Raffle"] = self.get_queryset()
        return annotate_raffles_with_available_tickets(qs)

    def get_by_id(self, raffle_id: uuid.UUID | str | None) -> "Raffle | None":
        if not raffle_id:
            return None
        try:
            return self.with_available_tickets().get(pk=raffle_id)
        except self.model.DoesNotExist:
            return None

    def get_by_slug(self, slug: str | None) -> "Raffle | None":
        if not slug:
            return None
        try:
            return self.with_available_tickets().get(slug=slug)
        except self.model.DoesNotExist:
            return None

    def update_raffle(self, raffle_id: uuid.UUID | str, **data) -> "Raffle | None":
        raffle = self.get_by_id(raffle_id)
        if raffle is None:
            return None

        updatable_fields = {
            "title",
            "slug",
            "description",
            "ticket_price",
            "max_tickets",
            "max_tickets_per_user",
            "draw_at",
            "status",
        }

        updated_fields = []
        for field_name, value in data.items():
            if field_name in updatable_fields:
                setattr(raffle, field_name, value)
                updated_fields.append(field_name)

        if updated_fields:
            updated_fields.append("updated_at")
            raffle.save(update_fields=updated_fields)

        return self.with_available_tickets().get(pk=raffle.pk)

    def list_paginated(self, page: int | str = 1, limit: int | str = 10) -> PaginatedResponse:
        try:
            page_int = int(page)
        except Exception:
            page_int = 1

        try:
            limit_int = int(limit)
        except Exception:
            limit_int = 10

        qs: QuerySet["Raffle"] = self.with_available_tickets().all()
        paginator = Paginator(qs, limit_int)
        page_obj = paginator.get_page(page_int)

        pagination: PaginationInfo = {
            "page": page_obj.number,
            "limit": limit_int,
            "total": paginator.count,
            "totalPages": paginator.num_pages,
            "hasNext": page_obj.has_next(),
            "hasPrev": page_obj.has_previous(),
        }

        return {
            "pagination": pagination,
            "raffles": list(page_obj.object_list),
        }
