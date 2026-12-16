"""Планировщик просмотра: чистые функции без HTTP и базы."""

from dataclasses import dataclass

from app.errors import AppError, media_incomplete


@dataclass
class WatchUnit:
    title: str
    kind: str
    runtime_minutes: int | None = None
    episode_count: int | None = None
    avg_episode_minutes: int | None = None
    progress_episode: int = 0
    progress_minutes: int = 0
    queue_item_id: int | None = None


@dataclass
class Segment:
    queue_item_id: int | None
    title: str
    kind: str
    minutes: int
    completes_item: bool
    partial: bool
    full_episodes: int | None
    partial_episode_minutes: int | None
    description: str


@dataclass
class SessionPlan:
    available_minutes: int
    unused_minutes: int
    total_remaining_minutes: int
    fits_in_session: bool
    message: str
    segments: list[Segment]


@dataclass
class SummaryItem:
    queue_item_id: int | None
    title: str
    remaining_minutes: int


@dataclass
class QueueSummary:
    total_remaining_minutes: int
    items: list[SummaryItem]


def assert_plannable(item: WatchUnit) -> None:
    kind = (item.kind or "").lower()
    if kind == "movie":
        if not item.runtime_minutes or item.runtime_minutes <= 0:
            raise media_incomplete(item.title, "укажите длительность фильма в минутах.")
        return
    if kind == "series":
        missing = []
        if not item.episode_count or item.episode_count <= 0:
            missing.append("число серий")
        if not item.avg_episode_minutes or item.avg_episode_minutes <= 0:
            missing.append("среднюю продолжительность серии в минутах")
        if missing:
            raise media_incomplete(item.title, "укажите " + " и ".join(missing) + ".")
        return
    raise media_incomplete(item.title, "тип должен быть фильмом (movie) или сериалом (series).")


def _series_progress(item: WatchUnit) -> tuple[int, int]:
    avg = item.avg_episode_minutes or 1
    episodes = max(0, item.progress_episode)
    minutes = max(0, item.progress_minutes)
    extra, minutes = divmod(minutes, avg)
    return episodes + extra, minutes


def total_minutes(item: WatchUnit) -> int:
    assert_plannable(item)
    if item.kind.lower() == "movie":
        return int(item.runtime_minutes)
    return int(item.episode_count) * int(item.avg_episode_minutes)


def watched_minutes(item: WatchUnit) -> int:
    total = total_minutes(item)
    if item.kind.lower() == "movie":
        return min(max(0, item.progress_minutes), total)
    episodes, minutes = _series_progress(item)
    watched = episodes * int(item.avg_episode_minutes) + minutes
    return min(watched, total)


def remaining_minutes(item: WatchUnit) -> int:
    return max(0, total_minutes(item) - watched_minutes(item))


def _series_chunk(item: WatchUnit, take: int) -> tuple[int, int]:
    """Сколько серий будет досмотрено до конца и сколько минут займёт незаконченная."""
    avg = int(item.avg_episode_minutes)
    _episodes, into = _series_progress(item)
    left_in_current = avg - into
    if take < left_in_current:
        return 0, take
    rest = take - left_in_current
    full = 1 + rest // avg
    partial = rest % avg
    return full, partial


def _describe(item: WatchUnit, minutes: int, completes: bool, full_eps: int | None, partial_mins: int | None) -> str:
    if item.kind.lower() == "movie":
        if completes:
            return f"Фильм целиком — {minutes} мин"
        return f"Часть фильма — {minutes} мин"
    if completes:
        return f"Досмотреть сериал — {minutes} мин"
    bits: list[str] = []
    if full_eps:
        bits.append(f"{full_eps} сер.")
    if partial_mins:
        bits.append(f"ещё {partial_mins} мин" if full_eps else f"{partial_mins} мин текущей серии")
    detail = ", ".join(bits) if bits else f"{minutes} мин"
    return f"{detail} ({minutes} мин)"


def queue_summary(items: list[WatchUnit]) -> QueueSummary:
    rows: list[SummaryItem] = []
    total = 0
    for item in items:
        left = remaining_minutes(item)
        total += left
        rows.append(SummaryItem(queue_item_id=item.queue_item_id, title=item.title, remaining_minutes=left))
    return QueueSummary(total_remaining_minutes=total, items=rows)


def plan_session(items: list[WatchUnit], available_minutes: int) -> SessionPlan:
    if available_minutes < 0:
        raise AppError("INVALID_TIME", "Свободное время не может быть отрицательным.", 422)
    if not items:
        raise AppError("QUEUE_EMPTY", "Очередь пуста. Добавьте фильм или сериал.", 400)

    pending: list[tuple[WatchUnit, int]] = []
    for item in items:
        left = remaining_minutes(item)
        if left > 0:
            pending.append((item, left))
    if not pending:
        raise AppError("QUEUE_EMPTY", "В очереди нет непросмотренных позиций.", 400)

    total_remaining = sum(left for _item, left in pending)
    segments: list[Segment] = []
    unused = available_minutes

    if available_minutes > 0:
        for item, left in pending:
            if unused <= 0:
                break
            take = min(unused, left)
            completes = take == left
            full_eps = None
            partial_mins = None
            if item.kind.lower() == "series":
                full_eps, partial_mins = _series_chunk(item, take)
                if completes and partial_mins == 0:
                    pass
            segments.append(
                Segment(
                    queue_item_id=item.queue_item_id,
                    title=item.title,
                    kind=item.kind.lower(),
                    minutes=take,
                    completes_item=completes,
                    partial=not completes,
                    full_episodes=full_eps,
                    partial_episode_minutes=partial_mins,
                    description=_describe(item, take, completes, full_eps, partial_mins),
                )
            )
            unused -= take

    fits = total_remaining <= available_minutes
    if available_minutes == 0:
        message = f"Свободного времени нет — ничего не запланировано. Вся очередь займёт {total_remaining} мин."
    elif fits:
        message = f"Вся очередь укладывается в свободное время. Останется {unused} мин."
    else:
        message = f"За отведённое время получится посмотреть часть очереди. Всего осталось {total_remaining} мин."

    return SessionPlan(
        available_minutes=available_minutes,
        unused_minutes=unused if available_minutes else 0,
        total_remaining_minutes=total_remaining,
        fits_in_session=fits,
        message=message,
        segments=segments,
    )
