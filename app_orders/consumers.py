"""
WebSocket consumers para acompanhamento em tempo real de pedidos.
"""

import json
import logging
from typing import Optional

from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser

from app_orders.models import Order

logger = logging.getLogger(__name__)


class OrderStatusConsumer(AsyncJsonWebsocketConsumer):
    """
    Consumer para acompanhar o status de um pedido em tempo real.

    O cliente se conecta via WebSocket e recebe atualizações quando
    o status do pedido muda (ex: de pending para paid).

    URL: ws://<host>/ws/orders/<order_id>/

    Mensagens recebidas pelo cliente:
    - {"type": "order_status", "order_id": "...", "status": "paid", "message": "..."}
    - {"type": "error", "message": "..."}
    """

    async def connect(self):
        """Aceita a conexão WebSocket e adiciona ao grupo do pedido."""
        self.order_id = self.scope["url_route"]["kwargs"]["order_id"]
        self.room_group_name = f"order_{self.order_id}"

        user = self.scope.get("user")

        # Verifica se o usuário está autenticado
        if not user or isinstance(user, AnonymousUser):
            logger.warning(f"Conexão rejeitada: usuário não autenticado para pedido {self.order_id}")
            await self.close(code=4001)
            return

        # Verifica se o pedido existe e pertence ao usuário
        order = await self.get_order(self.order_id, user)
        if order is None:
            logger.warning(f"Conexão rejeitada: pedido {self.order_id} não encontrado para usuário {user.id}")
            await self.close(code=4004)
            return

        # Adiciona ao grupo do pedido
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        logger.info(f"WebSocket conectado: user={user.id}, order={self.order_id}")

        # Envia status atual do pedido
        await self.send_json({
            "type": "connection_established",
            "order_id": str(order.id),
            "status": order.status,
            "message": "Conectado com sucesso. Você receberá atualizações em tempo real.",
        })

    async def disconnect(self, close_code):
        """Remove do grupo quando desconecta."""
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
            logger.info(f"WebSocket desconectado: order={self.order_id}, code={close_code}")

    async def receive_json(self, content):
        """
        Recebe mensagens do cliente.

        Por enquanto apenas suporta ping/pong para manter a conexão ativa.
        """
        message_type = content.get("type")

        if message_type == "ping":
            await self.send_json({"type": "pong"})
        else:
            await self.send_json({
                "type": "error",
                "message": f"Tipo de mensagem não suportado: {message_type}",
            })

    async def order_status(self, event):
        """
        Handler para mensagens de atualização de status.

        Chamado quando o grupo recebe uma mensagem do tipo 'order_status'.
        """
        await self.send_json({
            "type": "order_status",
            "order_id": event["order_id"],
            "status": event["status"],
            "previous_status": event.get("previous_status"),
            "message": event.get("message", ""),
            "paid_at": event.get("paid_at"),
        })

    async def payment_update(self, event):
        """
        Handler para atualizações de pagamento.

        Chamado quando há uma atualização no pagamento.
        """
        await self.send_json({
            "type": "payment_update",
            "order_id": event["order_id"],
            "payment_id": event.get("payment_id"),
            "payment_status": event["payment_status"],
            "message": event.get("message", ""),
        })

    @database_sync_to_async
    def get_order(self, order_id: str, user) -> Optional[Order]:
        """Busca o pedido verificando se pertence ao usuário."""
        try:
            return Order.objects.get(pk=order_id, user=user)
        except (Order.DoesNotExist, ValueError):
            return None


class UserOrdersConsumer(AsyncJsonWebsocketConsumer):
    """
    Consumer para acompanhar todos os pedidos de um usuário.

    O cliente se conecta e recebe atualizações de qualquer pedido do usuário.

    URL: ws://<host>/ws/orders/

    Útil para dashboards ou listagens que precisam de atualização em tempo real.
    """

    async def connect(self):
        """Aceita a conexão e adiciona ao grupo do usuário."""
        user = self.scope.get("user")

        if not user or isinstance(user, AnonymousUser):
            logger.warning("Conexão rejeitada: usuário não autenticado")
            await self.close(code=4001)
            return

        self.user_id = str(user.id)
        self.room_group_name = f"user_orders_{self.user_id}"

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        logger.info(f"WebSocket conectado: user={self.user_id} (todos os pedidos)")

        await self.send_json({
            "type": "connection_established",
            "message": "Conectado. Você receberá atualizações de todos os seus pedidos.",
        })

    async def disconnect(self, close_code):
        """Remove do grupo quando desconecta."""
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
            logger.info(f"WebSocket desconectado: user={self.user_id}, code={close_code}")

    async def receive_json(self, content):
        """Recebe mensagens do cliente."""
        message_type = content.get("type")

        if message_type == "ping":
            await self.send_json({"type": "pong"})
        else:
            await self.send_json({
                "type": "error",
                "message": f"Tipo de mensagem não suportado: {message_type}",
            })

    async def order_status(self, event):
        """Handler para atualizações de status de pedido."""
        await self.send_json({
            "type": "order_status",
            "order_id": event["order_id"],
            "status": event["status"],
            "previous_status": event.get("previous_status"),
            "message": event.get("message", ""),
            "paid_at": event.get("paid_at"),
        })

    async def payment_update(self, event):
        """Handler para atualizações de pagamento."""
        await self.send_json({
            "type": "payment_update",
            "order_id": event["order_id"],
            "payment_id": event.get("payment_id"),
            "payment_status": event["payment_status"],
            "message": event.get("message", ""),
        })
