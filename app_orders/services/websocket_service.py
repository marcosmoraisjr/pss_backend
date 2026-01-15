"""
Serviço para enviar notificações via WebSocket.
"""

import logging
from typing import Optional

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from app_orders.models import Order, OrderPayment

logger = logging.getLogger(__name__)


def notify_order_status_change(
    order: Order,
    previous_status: Optional[str] = None,
    message: Optional[str] = None,
) -> None:
    """
    Notifica via WebSocket que o status de um pedido mudou.

    Envia para:
    - Grupo específico do pedido (order_{order_id})
    - Grupo do usuário (user_orders_{user_id})
    """
    channel_layer = get_channel_layer()

    if channel_layer is None:
        logger.warning("Channel layer não configurado. Notificação WebSocket ignorada.")
        return

    order_group = f"order_{order.id}"
    user_group = f"user_orders_{order.user_id}"

    status_messages = {
        Order.Status.PAID: "Pagamento confirmado!",
        Order.Status.CANCELED: "Pedido cancelado.",
        Order.Status.EXPIRED: "Pedido expirado.",
        Order.Status.FAILED: "Falha no pagamento.",
    }

    event = {
        "type": "order_status",
        "order_id": str(order.id),
        "status": order.status,
        "previous_status": previous_status,
        "message": message or status_messages.get(order.status, f"Status atualizado para {order.status}"),
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
    }

    try:
        # Notifica o grupo do pedido específico
        async_to_sync(channel_layer.group_send)(order_group, event)

        # Notifica o grupo de todos os pedidos do usuário
        async_to_sync(channel_layer.group_send)(user_group, event)

        logger.info(
            f"Notificação WebSocket enviada: order={order.id}, status={order.status}"
        )
    except Exception as e:
        logger.exception(f"Erro ao enviar notificação WebSocket: {e}")


def notify_payment_update(
    payment: OrderPayment,
    message: Optional[str] = None,
) -> None:
    """
    Notifica via WebSocket que houve uma atualização no pagamento.
    """
    channel_layer = get_channel_layer()

    if channel_layer is None:
        logger.warning("Channel layer não configurado. Notificação WebSocket ignorada.")
        return

    order = payment.order
    order_group = f"order_{order.id}"
    user_group = f"user_orders_{order.user_id}"

    status_messages = {
        OrderPayment.Status.PAID: "Pagamento confirmado!",
        OrderPayment.Status.FAILED: "Pagamento falhou.",
        OrderPayment.Status.REFUNDED: "Pagamento reembolsado.",
        OrderPayment.Status.PROCESSING: "Pagamento em processamento...",
    }

    event = {
        "type": "payment_update",
        "order_id": str(order.id),
        "payment_id": str(payment.id),
        "payment_status": payment.status,
        "message": message or status_messages.get(payment.status, f"Pagamento atualizado: {payment.status}"),
    }

    try:
        async_to_sync(channel_layer.group_send)(order_group, event)
        async_to_sync(channel_layer.group_send)(user_group, event)

        logger.info(
            f"Notificação WebSocket enviada: payment={payment.id}, status={payment.status}"
        )
    except Exception as e:
        logger.exception(f"Erro ao enviar notificação WebSocket: {e}")
