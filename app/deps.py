import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import AppError
from app.models import User
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or not creds.credentials:
        raise AppError("UNAUTHORIZED", "Нужно войти в аккаунт.", 401)
    try:
        payload = decode_access_token(creds.credentials)
        user_id = int(payload.get("sub"))
    except (jwt.PyJWTError, TypeError, ValueError):
        raise AppError("UNAUTHORIZED", "Сессия недействительна. Войдите снова.", 401)
    user = db.get(User, user_id)
    if user is None:
        raise AppError("UNAUTHORIZED", "Пользователь не найден. Зарегистрируйтесь снова.", 401)
    return user
