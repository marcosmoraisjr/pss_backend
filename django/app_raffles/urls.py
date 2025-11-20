# app_raffles/urls.py
from django.urls import path
from rest_framework.routers import DefaultRouter
# Removidos: from rest_framework.response import Response, from rest_framework.decorators import api_view
from .views import RaffleViewSet, RaffleNumberViewSet # core_avatar (removido)

app_name = "raffles_api"

# Removida:
# @api_view(["GET"])
# def hello(request):
#     return Response({"mensagem": "API de Rifas ativa e funcionando."})

router = DefaultRouter()
router.register("raffles", RaffleViewSet, basename="raffles")
router.register("numbers", RaffleNumberViewSet, basename="numbers")

# Removida:
# urlpatterns = [
#     path("hello/", hello, name="hello"),
# ]
# Apenas URLs do router
urlpatterns = router.urls