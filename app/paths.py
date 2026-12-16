"""Пути для обычного запуска и для one-file exe (PyInstaller)."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_home() -> Path:
    """Каталог рядом с exe (или корень проекта) — сюда пишем data/, logs/, .env."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def resource_root() -> Path:
    """Каталог с упакованными ресурсами (статика)."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent


def static_dir() -> Path:
    if is_frozen():
        bundled = resource_root() / "app" / "static"
        if bundled.is_dir():
            return bundled
        alt = resource_root() / "static"
        if alt.is_dir():
            return alt
    return Path(__file__).resolve().parent / "static"


def ensure_runtime_dirs() -> None:
    home = app_home()
    (home / "data").mkdir(parents=True, exist_ok=True)
    (home / "logs").mkdir(parents=True, exist_ok=True)


def default_database_url() -> str:
    db_path = (app_home() / "data" / "app.db").resolve()
    return "sqlite:///" + db_path.as_posix()


def env_file_path() -> Path:
    return app_home() / ".env"
