"""Точка входа для one-file exe и обычного запуска без uvicorn CLI."""

from __future__ import annotations

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def _prepare_cwd() -> Path:
    if getattr(sys, "frozen", False):
        home = Path(sys.executable).resolve().parent
    else:
        home = Path(__file__).resolve().parent
    os.chdir(home)
    # Чтобы pydantic/dotenv и относительные пути видели каталог exe
    os.environ.setdefault("WATCHQUEUE_HOME", str(home))
    return home


def _port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def _pick_port(host: str, preferred: int) -> int:
    if _port_free(host, preferred):
        return preferred
    for port in range(preferred + 1, preferred + 20):
        if _port_free(host, port):
            return port
    raise RuntimeError(f"Не удалось найти свободный порт около {preferred}")


def _open_browser(url: str) -> None:
    time.sleep(1.2)
    try:
        webbrowser.open(url)
    except Exception:
        pass


def _configure_console() -> None:
    if sys.platform.startswith("win"):
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main() -> int:
    _configure_console()
    home = _prepare_cwd()
    (home / "data").mkdir(exist_ok=True)
    (home / "logs").mkdir(exist_ok=True)

    # Импорт после chdir, чтобы .env подхватился из каталога exe
    from app.config import get_settings
    from app.main import app
    import uvicorn

    get_settings.cache_clear()
    settings = get_settings()
    host = settings.host
    port = _pick_port(host, settings.port)
    url = f"http://{host}:{port}"

    print("=" * 56)
    print("  Очередь просмотра")
    print(f"  Каталог: {home}")
    print(f"  Откройте: {url}")
    print("  Остановка: закройте это окно или Ctrl+C")
    print("=" * 56)
    if not (home / ".env").exists():
        print("Подсказка: положите рядом файл .env с OMDB_API_KEY=ваш_ключ")
        print("Без ключа поиск не работает, ручное добавление — работает.")
    print()

    threading.Thread(target=_open_browser, args=(url,), daemon=True).start()
    uvicorn.run(app, host=host, port=port, log_level="info")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nОстановлено.")
        raise SystemExit(0)
