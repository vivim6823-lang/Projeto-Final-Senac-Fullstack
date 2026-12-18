from flask import Blueprint, g, jsonify, request

from services.reservas import reserve_seats
from services.store import ApiError, get_store, require_auth


assentos_bp = Blueprint("assentos", __name__)


@assentos_bp.get("/sessions/<int:session_id>/seats")
@assentos_bp.get("/sessoes/<int:session_id>/assentos")
def consultar_assentos(session_id):
    store = get_store()
    session = store.get_session(session_id)
    if session is None:
        raise ApiError(404, "session_not_found", "Sessão não encontrada.")
    with store.lock:
        reservations = store.active_reservations()
        occupied = set(store.occupied_seats[session_id])
        reserved = {
            seat
            for reservation in reservations
            if reservation["session_id"] == session_id
            for seat in reservation["seats"]
        }
    seats = [
        {
            "label": f"{row}{number}",
            "row": row,
            "number": number,
            "status": (
                "occupied"
                if f"{row}{number}" in occupied
                else "reserved"
                if f"{row}{number}" in reserved
                else "available"
            ),
        }
        for row in "ABCDEFGH"
        for number in range(1, 9)
    ]
    return jsonify(
        {
            "session_id": session_id,
            "room": session["room"],
            "rows": list("ABCDEFGH"),
            "seats_per_row": 8,
            "seats": seats,
            "available_count": 64 - len(occupied | reserved),
            "occupied_count": len(occupied),
            "reserved_count": len(reserved - occupied),
        }
    )


@assentos_bp.post("/reservas")
@require_auth
def reservar_assentos():
    result = reserve_seats(g.current_user["id"], request.get_json(silent=True))
    return jsonify(result), 201
