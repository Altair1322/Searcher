import uuid

from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import MediaItem, QueueItem
from app.movie_client import fetch_movie
from app.scheduler import WatchUnit, assert_plannable, remaining_minutes
from app.schemas import QueueCreate, QueuePatch


def to_watch_unit(item: QueueItem) -> WatchUnit:
    media = item.media
    kind = media.type
    runtime = item.runtime_minutes if item.runtime_minutes is not None else media.runtime_minutes
    episodes = item.episode_count if item.episode_count is not None else media.episode_count
    avg = item.avg_episode_minutes if item.avg_episode_minutes is not None else media.avg_episode_minutes
    return WatchUnit(
        title=media.title,
        kind=kind,
        runtime_minutes=runtime,
        episode_count=episodes,
        avg_episode_minutes=avg,
        progress_episode=item.progress_episode,
        progress_minutes=item.progress_minutes,
        queue_item_id=item.id,
    )


def remaining_or_error(item: QueueItem) -> tuple[int | None, str | None]:
    unit = to_watch_unit(item)
    try:
        return remaining_minutes(unit), None
    except AppError as exc:
        return None, exc.message


def _apply_snapshot(item: QueueItem, kind: str, runtime, episodes, avg, title: str) -> None:
    unit = WatchUnit(
        title=title,
        kind=kind,
        runtime_minutes=runtime,
        episode_count=episodes,
        avg_episode_minutes=avg,
    )
    assert_plannable(unit)
    item.runtime_minutes = runtime if kind == "movie" else None
    item.episode_count = episodes if kind == "series" else None
    item.avg_episode_minutes = avg if kind == "series" else None


def _next_position(db: Session, user_id: int) -> int:
    last = (
        db.query(QueueItem)
        .filter(QueueItem.user_id == user_id)
        .order_by(QueueItem.position.desc())
        .first()
    )
    return (last.position + 1) if last else 1


def _upsert_media(db: Session, payload: dict) -> MediaItem:
    media = db.query(MediaItem).filter(MediaItem.external_id == payload["external_id"]).one_or_none()
    if media is None:
        media = MediaItem(external_id=payload["external_id"], title=payload["title"], type=payload["type"])
        db.add(media)
    media.title = payload["title"]
    media.year = payload.get("year")
    media.type = payload["type"]
    media.poster = payload.get("poster")
    if payload.get("runtime_minutes") is not None:
        media.runtime_minutes = payload["runtime_minutes"]
    if payload.get("episode_count") is not None:
        media.episode_count = payload["episode_count"]
    if payload.get("avg_episode_minutes") is not None:
        media.avg_episode_minutes = payload["avg_episode_minutes"]
    db.flush()
    return media


def add_to_queue(db: Session, user_id: int, body: QueueCreate) -> QueueItem:
    if body.external_id:
        remote = fetch_movie(body.external_id)
        kind = remote["type"]
        runtime = body.runtime_minutes if body.runtime_minutes is not None else remote["runtime_minutes"]
        episodes = body.episode_count if body.episode_count is not None else remote["episode_count"]
        avg = body.avg_episode_minutes if body.avg_episode_minutes is not None else remote["avg_episode_minutes"]
        remote["runtime_minutes"] = runtime
        remote["episode_count"] = episodes
        remote["avg_episode_minutes"] = avg
        media = _upsert_media(db, remote)
        title = media.title
    else:
        kind = body.type
        runtime = body.runtime_minutes
        episodes = body.episode_count
        avg = body.avg_episode_minutes
        title = body.title
        media = _upsert_media(
            db,
            {
                "external_id": "local-" + uuid.uuid4().hex,
                "title": title,
                "year": body.year,
                "type": kind,
                "runtime_minutes": runtime,
                "episode_count": episodes,
                "avg_episode_minutes": avg,
                "poster": None,
            },
        )

    item = QueueItem(
        user_id=user_id,
        media_item_id=media.id,
        position=_next_position(db, user_id),
        status="planned",
        progress_episode=0,
        progress_minutes=0,
    )
    _apply_snapshot(item, kind, runtime, episodes, avg, title)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def _validate_progress(item: QueueItem) -> None:
    unit = to_watch_unit(item)
    assert_plannable(unit)
    if unit.kind.lower() == "series":
        if item.progress_episode > int(unit.episode_count):
            raise AppError(
                "VALIDATION_ERROR",
                "Число просмотренных серий больше, чем серий в сериале.",
                422,
            )
        if item.progress_episode == int(unit.episode_count) and item.progress_minutes > 0:
            raise AppError(
                "VALIDATION_ERROR",
                "Сериал уже досмотрен — минуты текущей серии должны быть 0.",
                422,
            )
        avg = int(unit.avg_episode_minutes)
        if item.progress_minutes >= avg:
            raise AppError(
                "VALIDATION_ERROR",
                "Минуты текущей серии не могут быть больше или равны средней длительности. Увеличьте число просмотренных серий.",
                422,
            )
    else:
        if item.progress_minutes > int(unit.runtime_minutes):
            raise AppError(
                "VALIDATION_ERROR",
                "Прогресс больше длительности фильма.",
                422,
            )


def update_queue_item(db: Session, item: QueueItem, body: QueuePatch) -> QueueItem:
    media = item.media
    kind = media.type
    if body.runtime_minutes is not None:
        item.runtime_minutes = body.runtime_minutes
    if body.episode_count is not None:
        item.episode_count = body.episode_count
    if body.avg_episode_minutes is not None:
        item.avg_episode_minutes = body.avg_episode_minutes
    if body.progress_episode is not None:
        item.progress_episode = body.progress_episode
    if body.progress_minutes is not None:
        item.progress_minutes = body.progress_minutes
    if body.status == "done":
        unit = to_watch_unit(item)
        assert_plannable(unit)
        if kind == "movie":
            item.progress_minutes = int(unit.runtime_minutes)
            item.progress_episode = 0
        else:
            item.progress_episode = int(unit.episode_count)
            item.progress_minutes = 0
        item.status = "done"
    elif body.status is not None:
        item.status = body.status

    _validate_progress(item)
    if body.status != "done":
        left, _err = remaining_or_error(item)
        if left == 0:
            item.status = "done"
        elif (item.progress_minutes or item.progress_episode) and item.status == "planned":
            item.status = "watching"
    db.commit()
    db.refresh(item)
    return item


def delete_queue_item(db: Session, item: QueueItem) -> None:
    user_id = item.user_id
    db.delete(item)
    db.flush()
    rest = (
        db.query(QueueItem)
        .filter(QueueItem.user_id == user_id)
        .order_by(QueueItem.position.asc(), QueueItem.id.asc())
        .all()
    )
    for index, row in enumerate(rest, start=1):
        row.position = index
    db.commit()


def reorder_queue(db: Session, user_id: int, ids: list[int]) -> list[QueueItem]:
    rows = db.query(QueueItem).filter(QueueItem.user_id == user_id).all()
    owned = {row.id for row in rows}
    if set(ids) != owned or len(ids) != len(owned):
        raise AppError(
            "INVALID_ORDER",
            "Список id не совпадает с вашей очередью.",
            422,
        )
    mapping = {row.id: row for row in rows}
    for index, item_id in enumerate(ids, start=1):
        mapping[item_id].position = index
    db.commit()
    return (
        db.query(QueueItem)
        .filter(QueueItem.user_id == user_id)
        .order_by(QueueItem.position.asc())
        .all()
    )


def list_queue(db: Session, user_id: int) -> list[QueueItem]:
    return (
        db.query(QueueItem)
        .filter(QueueItem.user_id == user_id)
        .order_by(QueueItem.position.asc(), QueueItem.id.asc())
        .all()
    )
