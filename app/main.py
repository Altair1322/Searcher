import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.database import init_engine
from app.errors import AppError
from app.paths import app_home, ensure_runtime_dirs, static_dir
from app.routers import auth, movies, plan, queue

STATIC_DIR = static_dir()
logger = logging.getLogger("watchqueue")


def setup_logging() -> None:
    root = logging.getLogger()
    if getattr(root, "_watchqueue_configured", False):
        return
    ensure_runtime_dirs()
    log_path = app_home() / "logs" / "app.log"
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    root.setLevel(logging.INFO)
    root.addHandler(file_handler)
    root.addHandler(stream_handler)
    root._watchqueue_configured = True


def error_body(code: str, message: str, details: dict | None = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or {}}}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_runtime_dirs()
    setup_logging()
    settings = get_settings()
    init_engine(settings.database_url)
    logger.info("База готова: %s", settings.database_url)
    logger.info("Статика: %s", STATIC_DIR)
    yield


app = FastAPI(title="Очередь просмотра", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(movies.router)
app.include_router(queue.router)
app.include_router(plan.router)


@app.exception_handler(AppError)
async def app_error_handler(_request, exc: AppError):
    logger.warning("%s: %s", exc.code, exc.message)
    return JSONResponse(status_code=exc.status_code, content=error_body(exc.code, exc.message, exc.details))


def _validation_parts(exc: RequestValidationError) -> list[dict]:
    cleaned = []
    for err in exc.errors():
        loc = [str(item) for item in err.get("loc", []) if item not in ("body", "query")]
        field = ".".join(loc) if loc else "запрос"
        message = str(err.get("msg") or "некорректное значение")
        prefix = "Value error, "
        if message.startswith(prefix):
            message = message[len(prefix):]
        cleaned.append({"field": field, "message": message})
    return cleaned


@app.exception_handler(RequestValidationError)
async def validation_handler(_request, exc: RequestValidationError):
    parts = _validation_parts(exc)
    message = "Проверьте введённые данные. " + "; ".join(f"{item['field']}: {item['message']}" for item in parts)
    return JSONResponse(status_code=422, content=error_body("VALIDATION_ERROR", message, {"errors": parts}))


@app.exception_handler(StarletteHTTPException)
async def http_handler(_request, exc: StarletteHTTPException):
    detail = exc.detail if isinstance(exc.detail, str) else "Запрос отклонён."
    return JSONResponse(status_code=exc.status_code, content=error_body("HTTP_ERROR", detail))


@app.exception_handler(Exception)
async def unhandled_handler(_request, exc: Exception):
    logger.exception("Необработанная ошибка: %s", exc)
    return JSONResponse(
        status_code=500,
        content=error_body(
            "INTERNAL",
            "Внутренняя ошибка сервера. Подробности записаны в logs/app.log.",
        ),
    )


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
