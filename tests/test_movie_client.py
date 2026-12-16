import httpx
import pytest

from app.config import get_settings
from app.errors import AppError
from app.movie_client import fetch_movie, parse_runtime, parse_year, search_movies


def test_parse_runtime_and_year():
    assert parse_runtime("142 min") == 142
    assert parse_runtime("N/A") is None
    assert parse_year("2014–2019") == "2014"
    assert parse_year("N/A") is None


def test_missing_api_key():
    get_settings.cache_clear()
    with pytest.raises(AppError) as exc:
        search_movies("matrix")
    assert exc.value.code == "EXTERNAL_API_UNAVAILABLE"
    assert "OMDB_API_KEY" in exc.value.message


def test_timeout_is_clear(monkeypatch):
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    get_settings.cache_clear()

    class FakeClient:
        def __init__(self, timeout=10.0):
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params=None):
            raise httpx.TimeoutException("slow")

    monkeypatch.setattr("app.movie_client.httpx.Client", FakeClient)
    with pytest.raises(AppError) as exc:
        search_movies("matrix")
    assert exc.value.code == "EXTERNAL_API_UNAVAILABLE"
    assert "не ответил" in exc.value.message


def test_fetch_normalizes_movie(monkeypatch):
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    get_settings.cache_clear()

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "Response": "True",
                "Title": "Example",
                "Year": "1999",
                "Type": "movie",
                "Runtime": "100 min",
                "Poster": "N/A",
                "imdbID": "tt0000111",
            }

    class FakeClient:
        def __init__(self, timeout=10.0):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params=None):
            return FakeResponse()

    monkeypatch.setattr("app.movie_client.httpx.Client", FakeClient)
    movie = fetch_movie("tt0000111")
    assert movie["runtime_minutes"] == 100
    assert movie["year"] == "1999"
    assert movie["type"] == "movie"
    assert movie["poster"] is None
    assert movie["episode_count"] is None
