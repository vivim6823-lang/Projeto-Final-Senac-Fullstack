from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from services.store import EMAIL_PATTERN, ApiError, get_store, require_auth


auth_bp = Blueprint("auth", __name__)


def json_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "invalid_body", "Envie os dados em formato JSON.")
    return body


def auth_response(user):
    token, expires_at = get_store().issue_token(
        user["id"], current_app.config["TOKEN_TTL_HOURS"]
    )
    return {
        "user": {"id": user["id"], "name": user["name"], "email": user["email"]},
        "access_token": token,
        "token_type": "Bearer",
        "expires_at": expires_at,
    }


@auth_bp.post("/auth/register")
def register():
    body = json_body()
    name = body.get("name")
    email = body.get("email")
    password = body.get("password")
    name = " ".join(name.split()) if isinstance(name, str) else ""
    if len(name) < 3 or len(name) > 120 or len(name.split()) < 2:
        raise ApiError(400, "invalid_name", "Informe seu nome completo.")
    if not isinstance(email, str) or len(email.strip()) > 254:
        raise ApiError(400, "invalid_email", "Informe um e-mail válido.")
    email = email.strip().lower()
    if not EMAIL_PATTERN.fullmatch(email):
        raise ApiError(400, "invalid_email", "Informe um e-mail válido.")
    if not isinstance(password, str) or len(password) < 6:
        raise ApiError(400, "invalid_password", "A senha deve ter pelo menos 6 caracteres.")
    if "confirm_password" in body and body["confirm_password"] != password:
        raise ApiError(400, "password_mismatch", "As senhas não conferem.")

    user = get_store().add_user(
        name, email, generate_password_hash(password)
    )
    if user is None:
        raise ApiError(409, "email_in_use", "Já existe uma conta com este e-mail.")
    return jsonify(auth_response(user)), 201


@auth_bp.post("/auth/login")
def login():
    body = json_body()
    email = body.get("email")
    password = body.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        raise ApiError(400, "invalid_credentials", "Informe e-mail e senha.")
    user = get_store().user_for_email(email.strip())
    if user is None or not check_password_hash(user["password_hash"], password):
        raise ApiError(401, "invalid_credentials", "E-mail ou senha incorretos.")
    return jsonify(auth_response(user))


@auth_bp.get("/me")
@require_auth
def me():
    return jsonify(
        {
            "user": {
                "id": g.current_user["id"],
                "name": g.current_user["name"],
                "email": g.current_user["email"],
            }
        }
    )


@auth_bp.post("/auth/logout")
@require_auth
def logout():
    get_store().revoke_token(g.access_token)
    return jsonify({"message": "Sessão encerrada."})
