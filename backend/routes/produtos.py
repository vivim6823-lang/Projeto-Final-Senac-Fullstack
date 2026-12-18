from flask import Blueprint, jsonify

from services.store import get_store


produtos_bp = Blueprint("produtos", __name__)


@produtos_bp.get("/snacks")
@produtos_bp.get("/produtos")
def listar_produtos():
    return jsonify(list(get_store().snacks.values()))
