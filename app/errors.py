class AppError(Exception):
    """Ошибка с кодом и текстом, который можно показать пользователю."""

    def __init__(self, code: str, message: str, status_code: int = 400, details: dict | None = None):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


def media_incomplete(title: str, reason: str) -> AppError:
    return AppError(
        "MEDIA_INCOMPLETE",
        f"Для «{title}» не хватает данных: {reason}",
        422,
        {"title": title},
    )
