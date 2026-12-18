from flask import Blueprint, g, jsonify, request

from services.pagamentos import simulate_payment
from services.reservas import create_order, get_user_order, user_orders
from services.store import ApiError, require_auth


pedidos_bp = Blueprint("pedidos", __name__)


@pedidos_bp.post("/orders")
@pedidos_bp.post("/pedidos")
@require_auth
def criar_pedido():
    return jsonify(create_order(g.current_user["id"], request.get_json(silent=True))), 201


@pedidos_bp.get("/me/orders")
@pedidos_bp.get("/meus-pedidos")
@pedidos_bp.get("/pedidos")
@require_auth
def historico_pedidos():
    return jsonify(user_orders(g.current_user["id"]))


@pedidos_bp.get("/orders/<int:order_id>")
@pedidos_bp.get("/pedidos/<int:order_id>")
@require_auth
def obter_pedido(order_id):
    order = get_user_order(g.current_user["id"], order_id)
    if order is None:
        raise ApiError(404, "order_not_found", "Pedido não encontrado.")
    return jsonify(order)


@pedidos_bp.post("/pagamentos")
@require_auth
def simular_pagamento():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError(400, "invalid_body", "Envie os dados do pagamento como objeto JSON.")
    payment = simulate_payment(
        payload.get("method"),
        payload.get("amount_cents"),
        payload.get("simulation", "approved"),
    )
    return jsonify(payment)
