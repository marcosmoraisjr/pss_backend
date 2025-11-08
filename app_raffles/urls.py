# app_raffles/urls.py
from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework.response import Response
from rest_framework.decorators import api_view
from .views import RaffleViewSet, RaffleNumberViewSet

app_name = "raffles_api"  # permite usar namespace no include()

@api_view(["GET"])
def hello(request):
    return Response({"mensagem": "API de Rifas ativa e funcionando."})

router = DefaultRouter()
# Rotas em PT-BR
router.register("rifas", RaffleViewSet, basename="rifas")
router.register("numeros", RaffleNumberViewSet, basename="numeros")

urlpatterns = [
    path("hello/", hello, name="hello"),
]

urlpatterns += router.urls
