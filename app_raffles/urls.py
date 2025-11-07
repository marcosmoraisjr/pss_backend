from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework.response import Response
from rest_framework.decorators import api_view

from .views import LotteryViewSet, RaffleViewSet, RaffleNumberViewSet

# Rota simples de teste
@api_view(["GET"])
def hello(request):
    return Response({"message": "API de Rifas ativa e funcionando."})


# Rotas principais da API
router = DefaultRouter()
router.register("lotteries", LotteryViewSet)
router.register("raffles", RaffleViewSet)
router.register("numbers", RaffleNumberViewSet)

urlpatterns = [
    path("hello/", hello, name="hello"),
]

urlpatterns += router.urls
