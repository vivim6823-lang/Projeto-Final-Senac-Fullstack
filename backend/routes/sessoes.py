from datetime import datetime

from flask import Blueprint, jsonify, request

from services.store import ApiError, get_store


sessoes_bp = Blueprint("sessoes", __name__)


@sessoes_bp.get("/cinemas")
def listar_cinemas():
    return jsonify(list(get_store().cinemas.values()))


@sessoes_bp.get("/sessions")
@sessoes_bp.get("/sessoes")
def listar_sessoes():
    store = get_store()
    movie_id = request.args.get("movie_id")
    cinema_id = request.args.get("cinema_id")
    session_date = request.args.get("date")
    if session_date:
        try:
            datetime.strptime(session_date, "%Y-%m-%d")
        except ValueError as error:
            raise ApiError(400, "invalid_date", "A data deve estar no formato AAAA-MM-DD.") from error
    sessions = [
        session
        for session in store.sessions
        if (not movie_id or session["movie"]["id"] == movie_id)
        and (not cinema_id or session["cinema"]["id"] == cinema_id)
        and (not session_date or session["date"] == session_date)
    ]
    return jsonify(sessions)


@sessoes_bp.get("/sessions/<int:session_id>")
@sessoes_bp.get("/sessoes/<int:session_id>")
def obter_sessao(session_id):
    session = get_store().get_session(session_id)
    if session is None:
        raise ApiError(404, "session_not_found", "Sessão não encontrada.")
    return jsonify(session)
