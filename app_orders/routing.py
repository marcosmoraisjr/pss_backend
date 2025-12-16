"""
Routing de WebSocket para o app_orders.
"""

from django.urls import path

from .consumers import OrderStatusConsumer, UserOrdersConsumer

websocket_urlpatterns = [
    # WebSocket para acompanhar um pedido específico
    # ws://<host>/ws/orders/<order_id>/
    path("ws/orders/<str:order_id>/", OrderStatusConsumer.as_asgi()),

    # WebSocket para acompanhar todos os pedidos do usuário
    # ws://<host>/ws/orders/
    path("ws/orders/", UserOrdersConsumer.as_asgi()),
]
