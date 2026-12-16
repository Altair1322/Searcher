"""Клиент OMDb: год, длительность, тип. Число серий OMDb не отдаёт — его вводят вручную."""

import re

import httpx

from app.config import get_settings
from app.errors import AppError

OMDB_URL = "https://www.omdbapi.com/"


def parse_runtime(value: str | None) -> int | None:
    if not value or value == "N/A":
        return None
    match = re.search(r"(\d+)", value)
    if not match:
        return None
    minutes = int(match.group(1))
    return minutes if minutes > 0 else None


def parse_year(value: str | None) -> str | None:
    if not value or value == "N/A":
        return None
    match = re.search(r"(\d{4})", value)
    return match.group(1) if match else value[:16]


def normalize_type(value: str | None) -> str:
    kind = (value or "").lower()
    if kind == "series":
        return "series"
    if kind in ("movie", "episode"):
        return "movie"
    raise AppError(
        "MEDIA_INCOMPLETE",
        f"Тип «{value or 'неизвестно'}» не поддерживается. Нужен фильм или сериал.",
        422,
    )


def _request(params: dict) -> dict:
    settings = get_settings()
    if not settings.omdb_api_key.strip():
        raise AppError(
            "EXTERNAL_API_UNAVAILABLE",
            "Не задан ключ OMDb. Укажите OMDB_API_KEY в файле .env или добавьте тайтл вручную.",
            503,
        )
    query = {**params, "apikey": settings.omdb_api_key.strip()}
    last_kind = "network"
    for _attempt in range(2):
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(OMDB_URL, params=query)
                response.raise_for_status()
                data = response.json()
            break
        except httpx.TimeoutException:
            last_kind = "timeout"
        except httpx.HTTPError:
            last_kind = "http"
    else:
        if last_kind == "timeout":
            message = "Сервис OMDb не ответил вовремя. Проверьте интернет и повторите поиск."
        else:
            message = "Сервис OMDb недоступен. Проверьте интернет и повторите поиск."
        raise AppError("EXTERNAL_API_UNAVAILABLE", message, 503)

    if data.get("Response") == "False":
        error_text = str(data.get("Error") or "")
        lowered = error_text.lower()
        if "too many" in lowered:
            raise AppError("VALIDATION_ERROR", "Слишком много совпадений. Уточните название.", 422)
        if "not found" in lowered or "incorrect imdb" in lowered:
            raise AppError("MOVIE_NOT_FOUND", "Ничего не найдено по этому запросу.", 404)
        if "key" in lowered or "limit" in lowered or "invalid" in lowered:
            raise AppError(
                "EXTERNAL_API_UNAVAILABLE",
                "OMDb отклонил запрос. Проверьте ключ API и лимит обращений.",
                503,
            )
        raise AppError("MOVIE_NOT_FOUND", error_text or "Ничего не найдено.", 404)
    return data


def search_movies(query: str) -> list[dict]:
    text = query.strip()
    if not text:
        raise AppError("VALIDATION_ERROR", "Введите название фильма или сериала.", 422)
    data = _request({"s": text})
    results = []
    for row in data.get("Search") or []:
        if not row.get("imdbID"):
            continue
        poster = row.get("Poster")
        if poster == "N/A":
            poster = None
        try:
            kind = normalize_type(row.get("Type"))
        except AppError:
            continue
        results.append(
            {
                "external_id": row.get("imdbID"),
                "title": row.get("Title") or "Без названия",
                "year": parse_year(row.get("Year")),
                "type": kind,
                "poster": poster,
            }
        )
    return results


def fetch_movie(external_id: str) -> dict:
    data = _request({"i": external_id, "plot": "short"})
    kind = normalize_type(data.get("Type"))
    poster = data.get("Poster")
    if poster == "N/A":
        poster = None
    return {
        "external_id": data.get("imdbID") or external_id,
        "title": data.get("Title") or "Без названия",
        "year": parse_year(data.get("Year")),
        "type": kind,
        "runtime_minutes": parse_runtime(data.get("Runtime")),
        "episode_count": None,
        "avg_episode_minutes": None,
        "poster": poster,
    }
