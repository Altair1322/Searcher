import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "pytest.db"
os.environ["DATABASE_URL"] = "sqlite:///" + DB_PATH.as_posix()
os.environ["SECRET_KEY"] = "test-secret"
os.environ["OMDB_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app import database
from app.main import app


@pytest.fixture(autouse=True)
def _reset_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client():
    DB_PATH.parent.mkdir(exist_ok=True)
    with TestClient(app) as test_client:
        database.Base.metadata.drop_all(bind=database.engine)
        database.Base.metadata.create_all(bind=database.engine)
        yield test_client
