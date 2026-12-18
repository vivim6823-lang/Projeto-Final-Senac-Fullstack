from flask import Blueprint, jsonify, request

from services.store import ApiError, get_store


filmes_bp = Blueprint("filmes", __name__)


@filmes_bp.get("/movies.json")
@filmes_bp.get("/movies")
@filmes_bp.get("/filmes")
def listar_filmes():
    store = get_store()
    movies = list(store.movies.values())
    query = request.args.get("q", "").strip().casefold()
    if query:
        movies = [
            movie
            for movie in movies
            if query in movie["title"].casefold()
            or query in movie["description"].casefold()
        ]
    return jsonify(movies)


@filmes_bp.get("/filmes/<movie_id>")
@filmes_bp.get("/movies/<movie_id>")
def obter_filme(movie_id):
    movie = get_store().movies.get(movie_id)
    if movie is None:
        raise ApiError(404, "movie_not_found", "Filme não encontrado.")
    return jsonify(movie)
