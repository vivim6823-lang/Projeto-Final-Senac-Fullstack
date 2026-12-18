import re
import secrets
from datetime import datetime, timedelta

from services.pagamentos import simulate_payment
from services.store import ApiError, get_store, now_utc


SEAT_PATTERN = re.compile(r"^[A-H][1-8]$")
TICKET_TYPES = {"full", "half"}


def create_order(user_id, payload):
    store = get_store()
    if not isinstance(payload, dict):
        raise ApiError(400, "invalid_body", "Envie os dados do pedido como objeto JSON.")

    session_id = payload.get("session_id")
    if isinstance(session_id, bool) or not isinstance(session_id, int):
        raise ApiError(400, "invalid_session", "Informe o identificador da sessão.")
    session = store.get_session(session_id)
    if session is None:
        raise ApiError(404, "session_not_found", "Sessão não encontrada.")
    if datetime.fromisoformat(session["starts_at"]) <= datetime.now():
        raise ApiError(409, "session_started", "Não é possível reservar uma sessão iniciada.")

    raw_tickets = payload.get("tickets")
    if not isinstance(raw_tickets, dict) or set(raw_tickets) - TICKET_TYPES:
        raise ApiError(400, "invalid_tickets", "Informe ingressos inteiros e meia-entrada.")
    tickets = {}
    for ticket_type in ("full", "half"):
        amount = raw_tickets.get(ticket_type, 0)
        if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
            raise ApiError(400, "invalid_tickets", "A quantidade de ingressos é inválida.")
        tickets[ticket_type] = amount
    ticket_count = sum(tickets.values())
    if not 1 <= ticket_count <= 8:
        raise ApiError(400, "invalid_tickets", "A compra deve ter entre 1 e 8 ingressos.")

    raw_seats = payload.get("seats")
    if not isinstance(raw_seats, list) or len(raw_seats) != ticket_count:
        raise ApiError(400, "seat_count_mismatch", "Selecione um assento para cada ingresso.")
    if any(not isinstance(seat, str) for seat in raw_seats):
        raise ApiError(400, "invalid_seat", "Um ou mais assentos são inválidos.")
    seats = [seat.strip().upper() for seat in raw_seats]
    if any(not SEAT_PATTERN.fullmatch(seat) for seat in seats):
        raise ApiError(400, "invalid_seat", "Assentos devem estar entre A1 e H8.")
    if len(set(seats)) != len(seats):
        raise ApiError(400, "duplicate_seat", "Não é possível selecionar um assento duas vezes.")

    raw_snacks = payload.get("snacks", {})
    if not isinstance(raw_snacks, dict):
        raise ApiError(400, "invalid_snacks", "Informe produtos e quantidades.")
    quantities = {}
    for snack_id, quantity in raw_snacks.items():
        if not isinstance(snack_id, str):
            raise ApiError(400, "invalid_snacks", "Identificador de produto inválido.")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or not 0 <= quantity <= 10:
            raise ApiError(400, "invalid_snacks", "A quantidade de cada produto deve estar entre 0 e 10.")
        if quantity:
            quantities[snack_id] = quantity
    unknown_snacks = set(quantities) - set(store.snacks)
    if unknown_snacks:
        raise ApiError(400, "unknown_snack", "Um ou mais produtos não estão disponíveis.")

    payment_method = payload.get("payment_method", payload.get("payment"))
    payment_result = payload.get("payment_simulation", "approved")
    ticket_prices = session["ticket_prices"]
    ticket_total_cents = (
        tickets["full"] * ticket_prices["full_cents"]
        + tickets["half"] * ticket_prices["half_cents"]
    )
    snack_items = [
        {
            "id": snack_id,
            "name": store.snacks[snack_id]["name"],
            "quantity": quantity,
            "unit_price_cents": round(store.snacks[snack_id]["price"] * 100),
            "subtotal_cents": round(store.snacks[snack_id]["price"] * 100) * quantity,
        }
        for snack_id, quantity in quantities.items()
    ]
    snack_total_cents = sum(item["subtotal_cents"] for item in snack_items)
    total_cents = ticket_total_cents + snack_total_cents
    payment = simulate_payment(payment_method, total_cents, payment_result)
    if payment["status"] == "refused":
        raise ApiError(
            402,
            "payment_refused",
            "O pagamento foi recusado na simulação. Nenhum assento foi reservado.",
        )

    with store.lock:
        store.active_reservations()
        occupied = store.occupied_seats[session_id]
        reservation_id = payload.get("reservation_id")
        own_reservation = None
        if reservation_id:
            own_reservation = store.reservations.get(reservation_id)
            if (
                own_reservation is None
                or own_reservation["user_id"] != user_id
                or own_reservation["session_id"] != session_id
                or set(own_reservation["seats"]) != set(seats)
            ):
                raise ApiError(
                    409,
                    "reservation_invalid",
                    "A reserva temporária não existe ou não corresponde a este pedido.",
                )
        held_by_others = {
            seat
            for reservation in store.active_reservations()
            if reservation["id"] != reservation_id
            and reservation["session_id"] == session_id
            for seat in reservation["seats"]
        }
        unavailable = sorted((set(seats) & occupied) | (set(seats) & held_by_others))
        if unavailable:
            raise ApiError(
                409,
                "seat_unavailable",
                f"Assento(s) indisponível(is): {', '.join(unavailable)}.",
            )

        tickets_for_order = []
        ticket_types = [
            ticket_type
            for ticket_type in ("full", "half")
            for _ in range(tickets[ticket_type])
        ]
        price_by_type = {
            "full": ticket_prices["full_cents"],
            "half": ticket_prices["half_cents"],
        }
        for ticket_type, seat in zip(ticket_types, seats):
            tickets_for_order.append(
                {
                    "type": ticket_type,
                    "seat": seat,
                    "price_cents": price_by_type[ticket_type],
                    "price": price_by_type[ticket_type] / 100,
                }
            )

        order_id = store.next_order_id
        store.next_order_id += 1
        reference = f"CM-{secrets.token_hex(4).upper()}"
        order = {
            "order": {
                "id": order_id,
                "reference": reference,
                "status": "confirmed",
                "created_at": now_utc().isoformat(timespec="seconds"),
            },
            "user_id": user_id,
            "movie": dict(session["movie"]),
            "cinema": dict(session["cinema"]),
            "session": {
                "id": session_id,
                "date": session["date"],
                "time": session["time"],
                "starts_at": session["starts_at"],
                "room": dict(session["room"]),
            },
            "tickets": tickets_for_order,
            "snacks": snack_items,
            "payment": payment,
            "totals": {
                "tickets_cents": ticket_total_cents,
                "snacks_cents": snack_total_cents,
                "total_cents": total_cents,
                "total": total_cents / 100,
            },
        }
        store.occupied_seats[session_id].update(seats)
        if reservation_id:
            store.reservations.pop(reservation_id, None)
        store.orders[order_id] = order
        return public_order(order)


def reserve_seats(user_id, payload):
    store = get_store()
    if not isinstance(payload, dict):
        raise ApiError(400, "invalid_body", "Envie os dados da reserva como objeto JSON.")
    session_id = payload.get("session_id")
    if isinstance(session_id, bool) or not isinstance(session_id, int):
        raise ApiError(400, "invalid_session", "Informe o identificador da sessão.")
    session = store.get_session(session_id)
    if session is None:
        raise ApiError(404, "session_not_found", "Sessão não encontrada.")
    if datetime.fromisoformat(session["starts_at"]) <= datetime.now():
        raise ApiError(409, "session_started", "Não é possível reservar uma sessão iniciada.")

    raw_seats = payload.get("seats")
    if not isinstance(raw_seats, list) or not 1 <= len(raw_seats) <= 8:
        raise ApiError(400, "invalid_seats", "Selecione de 1 a 8 assentos.")
    if any(not isinstance(seat, str) for seat in raw_seats):
        raise ApiError(400, "invalid_seat", "Um ou mais assentos são inválidos.")
    seats = [seat.strip().upper() for seat in raw_seats]
    if any(not SEAT_PATTERN.fullmatch(seat) for seat in seats):
        raise ApiError(400, "invalid_seat", "Assentos devem estar entre A1 e H8.")
    if len(set(seats)) != len(seats):
        raise ApiError(400, "duplicate_seat", "Não é possível reservar um assento duas vezes.")

    with store.lock:
        store.active_reservations()
        occupied = store.occupied_seats[session_id]
        held_seats = {
            seat
            for reservation in store.reservations.values()
            if reservation["session_id"] == session_id
            for seat in reservation["seats"]
        }
        unavailable = sorted(set(seats) & (occupied | held_seats))
        if unavailable:
            raise ApiError(
                409,
                "seat_unavailable",
                f"Assento(s) indisponível(is): {', '.join(unavailable)}.",
            )

        reservation_id = f"RV-{secrets.token_hex(4).upper()}"
        expires_at = now_utc() + timedelta(minutes=10)
        store.reservations[reservation_id] = {
            "id": reservation_id,
            "user_id": user_id,
            "session_id": session_id,
            "seats": seats,
            "status": "reserved",
            "expires_at": expires_at,
        }
        return {
            "reservation_id": reservation_id,
            "session_id": session_id,
            "seats": seats,
            "status": "reserved",
            "expires_at": expires_at.isoformat(timespec="seconds"),
        }


def public_order(order):
    return {key: value for key, value in order.items() if key != "user_id"}


def user_orders(user_id):
    store = get_store()
    with store.lock:
        store.active_reservations()
        return [
            public_order(order)
            for order in sorted(
                store.orders.values(),
                key=lambda value: value["order"]["created_at"],
                reverse=True,
            )
            if order["user_id"] == user_id
        ]


def get_user_order(user_id, order_id):
    order = get_store().orders.get(order_id)
    if order is None or order["user_id"] != user_id:
        return None
    return public_order(order)
