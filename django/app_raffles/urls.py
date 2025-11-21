from django.urls import path

from .views import (
    RaffleListCreateView,
    RaffleDetailView,
    RaffleBySlugView,
)

urlpatterns = [
    path(
        "raffles/",
        RaffleListCreateView.as_view(),
        name="raffle_list_create",
    ),
    path(
        "raffles/<uuid:raffle_id>/",
        RaffleDetailView.as_view(),
        name="raffle_detail",
    ),
    path(
        "raffles/slug/<slug:slug>/",
        RaffleBySlugView.as_view(),
        name="raffle_by_slug",
    ),
]
