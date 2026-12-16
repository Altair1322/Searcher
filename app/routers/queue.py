from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.errors import AppError
from app.models import QueueItem, User
from app.queue_logic import (
    add_to_queue,
    delete_queue_item,
    list_queue,
    remaining_or_error,
    reorder_queue,
    update_queue_item,
)
from app.schemas import MediaOut, QueueCreate, QueueItemOut, QueuePatch, ReorderIn

router = APIRouter(prefix="/api/queue", tags=["queue"])


def _media_out(item: QueueItem) -> MediaOut:
    media = item.media
    return MediaOut(
        id=media.id,
        external_id=media.external_id,
        title=media.title,
        year=media.year,
        type=media.type,
        runtime_minutes=media.runtime_minutes,
        episode_count=media.episode_count,
        avg_episode_minutes=media.avg_episode_minutes,
        poster=media.poster,
    )


def _item_out(item: QueueItem) -> QueueItemOut:
    remaining, error = remaining_or_error(item)
    return QueueItemOut(
        id=item.id,
        position=item.position,
        status=item.status,
        progress_episode=item.progress_episode,
        progress_minutes=item.progress_minutes,
        runtime_minutes=item.runtime_minutes,
        episode_count=item.episode_count,
        avg_episode_minutes=item.avg_episode_minutes,
        remaining_minutes=remaining,
        plannable=error is None,
        plan_error=error,
        media=_media_out(item),
    )


def _own_item(db: Session, user: User, item_id: int) -> QueueItem:
    item = db.get(QueueItem, item_id)
    if item is None or item.user_id != user.id:
        raise AppError("NOT_FOUND", "Элемент очереди не найден.", 404)
    return item


@router.get("", response_model=list[QueueItemOut])
def get_queue(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [_item_out(item) for item in list_queue(db, user.id)]


@router.post("", response_model=QueueItemOut, status_code=201)
def create_queue_item(
    body: QueueCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = add_to_queue(db, user.id, body)
    return _item_out(item)


@router.patch("/{item_id}", response_model=QueueItemOut)
def patch_queue_item(
    item_id: int,
    body: QueuePatch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = _own_item(db, user, item_id)
    update_queue_item(db, item, body)
    return _item_out(item)


@router.delete("/{item_id}", status_code=204)
def remove_queue_item(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = _own_item(db, user, item_id)
    delete_queue_item(db, item)


@router.put("/reorder", response_model=list[QueueItemOut])
def reorder(
    body: ReorderIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = reorder_queue(db, user.id, body.ids)
    return [_item_out(item) for item in rows]
