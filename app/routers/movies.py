from fastapi import APIRouter, Depends, Query

from app.deps import get_current_user
from app.models import User
from app.movie_client import search_movies
from app.schemas import SearchHit

router = APIRouter(prefix="/api/movies", tags=["movies"])


@router.get("/search", response_model=list[SearchHit])
def search(q: str = Query(default=""), _user: User = Depends(get_current_user)):
    return [SearchHit(**row) for row in search_movies(q)]
