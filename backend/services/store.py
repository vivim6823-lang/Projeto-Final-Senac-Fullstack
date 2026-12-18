import re
import secrets
import threading
from datetime import date, datetime, time, timedelta, timezone
from functools import wraps

from flask import current_app, g, request


class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def now_utc():
    return datetime.now(timezone.utc)


def get_store():
    return current_app.config["STORE"]


def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        authorization = request.headers.get("Authorization", "")
        scheme, separator, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not separator or not token.strip():
            raise ApiError(
                401,
                "authentication_required",
                "Entre na sua conta para continuar.",
            )
        user = get_store().user_for_token(token.strip())
        if user is None:
            raise ApiError(401, "invalid_token", "A sessão expirou ou o token é inválido.")
        g.current_user = user
        g.access_token = token.strip()
        return view(*args, **kwargs)

    return wrapped


MOVIES = [
    {
        "id": "duna-parte-dois",
        "title": "Duna: Parte Dois",
        "featured": True,
        "filterGenre": "Ficção científica",
        "genreLabel": "Ficção científica",
        "detailGenre": "Ficção científica",
        "duration": "2h 46min",
        "metaCategory": "Aventura",
        "rating": "14",
        "room": "Sala IMAX",
        "poster": "/api/imagem/59b99e4ad4824d212f74f14dc93b787fb565dcf8d1e58918b43e380dbd015182._UR2000,3000_.jpg",
        "posterAlt": "Imagem ilustrativa de um planeta distante para Duna: Parte Dois",
        "posterTag": "Estreia",
        "posterLabel": "Uma jornada sem limites",
        "description": "Paul Atreides une forças com Chani e os Fremen enquanto enfrenta escolhas decisivas pelo futuro de Arrakis.",
        "reviews": [
            {
                "author": "Marina R.",
                "text": "Visual grandioso e uma trilha sonora que deixa a experiência ainda mais intensa.",
                "rating": 5,
            },
            {
                "author": "Caio M.",
                "text": "Aventura envolvente; vale muito a pena ver na tela grande.",
                "rating": 5,
            },
        ],
    },
    {
        "id": "interestelar",
        "title": "Interestelar",
        "featured": False,
        "filterGenre": "Ficção científica",
        "genreLabel": "Ficção científica",
        "detailGenre": "Ficção científica",
        "duration": "2h 49min",
        "metaCategory": "Aventura",
        "rating": "10",
        "room": "Sala 3",
        "poster": "/api/imagem/Interstellar_Filme.png",
        "posterAlt": "Imagem ilustrativa da Terra vista do espaço para Interestelar",
        "posterTag": None,
        "posterLabel": "Uma jornada entre estrelas",
        "description": "Quando a Terra enfrenta um futuro incerto, uma equipe parte em uma jornada espacial em busca de um novo lar para a humanidade.",
        "reviews": [
            {
                "author": "Beatriz L.",
                "text": "Uma história emocionante que dá vontade de conversar depois da sessão.",
                "rating": 5,
            },
            {
                "author": "Rafael P.",
                "text": "Fotografia incrível. A experiência no cinema faz diferença.",
                "rating": 5,
            },
        ],
    },
    {
        "id": "oppenheimer",
        "title": "Oppenheimer",
        "featured": False,
        "filterGenre": "Drama",
        "genreLabel": "Drama histórico",
        "detailGenre": "Drama histórico",
        "duration": "3h 00min",
        "metaCategory": "Drama",
        "rating": "16",
        "room": "Sala 2",
        "poster": "/api/imagem/MV5BOGRmMDc3ZWYtNTJlYS00ZDdhLWI4OTgtNDIxNWI5YTMxNzdkXkEyXkFqcGc@._V1_.jpg",
        "posterAlt": "",
        "posterTag": "Em destaque",
        "posterLabel": "Uma decisão que mudou a história",
        "description": "A trajetória do físico J. Robert Oppenheimer e os dilemas enfrentados durante o desenvolvimento da bomba atômica.",
        "reviews": [
            {
                "author": "Luiza F.",
                "text": "Atuações marcantes e um retrato que prende a atenção do começo ao fim.",
                "rating": 5,
            },
            {
                "author": "Pedro A.",
                "text": "Um filme denso, com muita coisa para refletir depois.",
                "rating": 4,
            },
        ],
    },
    {
        "id": "divertida-mente-2",
        "title": "Divertida Mente 2",
        "featured": False,
        "filterGenre": "Animação",
        "genreLabel": "Animação",
        "detailGenre": "Animação",
        "duration": "1h 36min",
        "metaCategory": "Família",
        "rating": "Livre",
        "room": "Sala Família",
        "poster": "/api/imagem/images.jpg",
        "posterAlt": "Imagem ilustrativa de uma sala de cinema para Divertida Mente 2",
        "posterTag": None,
        "posterLabel": "Toda emoção tem seu lugar",
        "description": "Com a chegada da adolescência, Riley conhece novas emoções enquanto sua mente passa por grandes mudanças.",
        "reviews": [
            {
                "author": "Nina C.",
                "text": "Divertido para as crianças e cheio de momentos com que os adultos se identificam.",
                "rating": 5,
            },
            {
                "author": "André G.",
                "text": "Uma sessão leve e ótima para assistir em família.",
                "rating": 5,
            },
        ],
    },
]

CINEMAS = [
    {
        "id": "cinemax-centro",
        "name": "CineMax Centro",
        "address": "Av. Paulista, 1000 — São Paulo, SP",
    },
    {
        "id": "cinemax-shopping",
        "name": "CineMax Shopping",
        "address": "Rua do Cinema, 250 — São Paulo, SP",
    },
]

SNACKS = [
    {
        "id": "combo-cine",
        "name": "Combo Cine",
        "detail": "Pipoca grande + 2 refrigerantes",
        "price": 52,
        "icon": "🍿",
        "kind": "combo",
    },
    {
        "id": "combo-familia",
        "name": "Combo Família",
        "detail": "2 pipocas grandes + 4 refrigerantes",
        "price": 84,
        "icon": "🍿",
        "kind": "combo",
    },
    {
        "id": "pipoca-pequena",
        "name": "Pipoca pequena",
        "detail": "Pipoca clássica individual",
        "price": 18,
        "icon": "🍿",
        "kind": "item",
    },
    {
        "id": "pipoca-media",
        "name": "Pipoca média",
        "detail": "Pipoca clássica para compartilhar",
        "price": 23,
        "icon": "🍿",
        "kind": "item",
    },
    {
        "id": "pipoca",
        "name": "Pipoca grande",
        "detail": "Clássica, para compartilhar",
        "price": 28,
        "icon": "🍿",
        "kind": "item",
    },
    {
        "id": "refri",
        "name": "Refrigerante",
        "detail": "Copo de 700 ml",
        "price": 16,
        "icon": "🥤",
        "kind": "item",
    },
    {
        "id": "agua",
        "name": "Água",
        "detail": "Garrafa de 500 ml",
        "price": 10,
        "icon": "💧",
        "kind": "item",
    },
    {
        "id": "chocolate",
        "name": "Chocolate",
        "detail": "Barra individual",
        "price": 12,
        "icon": "🍫",
        "kind": "item",
    },
]


class InMemoryStore:
    """Temporary repository; replace this adapter with database-backed methods later."""

    def __init__(self):
        self.lock = threading.RLock()
        self.movies = {movie["id"]: dict(movie) for movie in MOVIES}
        self.cinemas = {cinema["id"]: dict(cinema) for cinema in CINEMAS}
        self.snacks = {snack["id"]: dict(snack) for snack in SNACKS}
        self.users_by_id = {}
        self.user_ids_by_email = {}
        self.tokens = {}
        self.orders = {}
        self.reservations = {}
        self.next_user_id = 1
        self.next_order_id = 1
        self.sessions = self._make_sessions()
        self.occupied_seats = {
            session["id"]: {"A3", "B6", "C2", "D7", "F4"}
            for session in self.sessions
        }

    def _make_sessions(self):
        session_list = []
        times = (time(14, 20), time(17, 10), time(20, 0), time(22, 40))
        today = date.today()
        current_time = datetime.now()
        for day_offset in range(14):
            session_date = today + timedelta(days=day_offset)
            for movie_id, movie in self.movies.items():
                for cinema_id, cinema in self.cinemas.items():
                    for session_time in times:
                        start = datetime.combine(session_date, session_time)
                        if start <= current_time:
                            continue
                        starts_at = start.isoformat(timespec="seconds")
                        session_list.append(
                            {
                                "id": len(session_list) + 1,
                                "movie": {"id": movie_id, "title": movie["title"]},
                                "cinema": dict(cinema),
                                "room": {
                                    "id": f"{cinema_id}-{movie_id}",
                                    "name": movie["room"],
                                },
                                "starts_at": starts_at,
                                "date": session_date.isoformat(),
                                "time": session_time.strftime("%H:%M"),
                                "ticket_prices": {
                                    "full": 32,
                                    "half": 16,
                                    "full_cents": 3200,
                                    "half_cents": 1600,
                                },
                                "capacity": 64,
                            }
                        )
        return session_list

    def add_user(self, name, email, password_hash):
        with self.lock:
            if email.casefold() in self.user_ids_by_email:
                return None
            user = {
                "id": self.next_user_id,
                "name": name,
                "email": email,
                "password_hash": password_hash,
                "created_at": now_utc().isoformat(timespec="seconds"),
            }
            self.next_user_id += 1
            self.users_by_id[user["id"]] = user
            self.user_ids_by_email[email.casefold()] = user["id"]
            return user

    def user_for_email(self, email):
        user_id = self.user_ids_by_email.get(email.casefold())
        return self.users_by_id.get(user_id)

    def issue_token(self, user_id, ttl_hours=24):
        token = secrets.token_urlsafe(32)
        expires_at = now_utc() + timedelta(hours=ttl_hours)
        self.tokens[token] = {"user_id": user_id, "expires_at": expires_at}
        return token, expires_at.isoformat(timespec="seconds")

    def user_for_token(self, token):
        token_data = self.tokens.get(token)
        if token_data is None or token_data["expires_at"] <= now_utc():
            self.tokens.pop(token, None)
            return None
        return self.users_by_id.get(token_data["user_id"])

    def revoke_token(self, token):
        self.tokens.pop(token, None)

    def active_reservations(self):
        current_time = now_utc()
        expired_ids = [
            reservation_id
            for reservation_id, reservation in self.reservations.items()
            if reservation["expires_at"] <= current_time
        ]
        for reservation_id in expired_ids:
            self.reservations.pop(reservation_id, None)
        return list(self.reservations.values())

    def get_session(self, session_id):
        if isinstance(session_id, bool):
            return None
        return next((session for session in self.sessions if session["id"] == session_id), None)


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
