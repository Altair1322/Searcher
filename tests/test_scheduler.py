import pytest

from app.errors import AppError
from app.scheduler import WatchUnit, plan_session, queue_summary, remaining_minutes


def series(title="Сериал", episodes=3, avg=40, progress_episode=0, progress_minutes=0, item_id=1):
    return WatchUnit(
        title=title,
        kind="series",
        episode_count=episodes,
        avg_episode_minutes=avg,
        progress_episode=progress_episode,
        progress_minutes=progress_minutes,
        queue_item_id=item_id,
    )


def movie(title="Фильм", runtime=120, progress=0, item_id=2):
    return WatchUnit(
        title=title,
        kind="movie",
        runtime_minutes=runtime,
        progress_minutes=progress,
        queue_item_id=item_id,
    )


def test_session_splits_series_then_stops_before_movie():
    plan = plan_session([series(), movie()], 90)
    assert plan.total_remaining_minutes == 240
    assert plan.fits_in_session is False
    assert plan.unused_minutes == 0
    assert len(plan.segments) == 1
    segment = plan.segments[0]
    assert segment.minutes == 90
    assert segment.partial is True
    assert segment.full_episodes == 2
    assert segment.partial_episode_minutes == 10
    assert "2 сер." in segment.description


def test_whole_queue_fits():
    plan = plan_session([series(), movie()], 300)
    assert plan.fits_in_session is True
    assert plan.unused_minutes == 60
    assert [segment.completes_item for segment in plan.segments] == [True, True]


def test_empty_queue():
    with pytest.raises(AppError) as exc:
        plan_session([], 30)
    assert exc.value.code == "QUEUE_EMPTY"


def test_available_zero_returns_empty_plan():
    plan = plan_session([movie(runtime=50)], 0)
    assert plan.segments == []
    assert plan.total_remaining_minutes == 50
    assert plan.fits_in_session is False
    assert "ничего не запланировано" in plan.message


def test_negative_time():
    with pytest.raises(AppError) as exc:
        plan_session([movie()], -5)
    assert exc.value.code == "INVALID_TIME"


def test_series_without_episode_data():
    item = WatchUnit(title="Дыра", kind="series")
    with pytest.raises(AppError) as exc:
        remaining_minutes(item)
    assert exc.value.code == "MEDIA_INCOMPLETE"
    assert "Дыра" in exc.value.message


def test_movie_longer_than_window_is_partial():
    plan = plan_session([movie(runtime=120)], 40)
    assert plan.segments[0].minutes == 40
    assert plan.segments[0].partial is True
    assert plan.segments[0].completes_item is False
    assert plan.total_remaining_minutes == 120


def test_progress_inside_current_episode():
    item = series(progress_episode=0, progress_minutes=30)
    assert remaining_minutes(item) == 90
    plan = plan_session([item], 20)
    segment = plan.segments[0]
    assert segment.full_episodes == 1
    assert segment.partial_episode_minutes == 10
    assert segment.minutes == 20


def test_skips_finished_item():
    plan = plan_session([movie(runtime=100, progress=100, item_id=1), movie(title="Дальше", runtime=50, item_id=3)], 30)
    assert len(plan.segments) == 1
    assert plan.segments[0].title == "Дальше"
    assert plan.segments[0].minutes == 30
    assert plan.total_remaining_minutes == 50


def test_summary_sums_remaining():
    summary = queue_summary([series(), movie(progress=20)])
    assert summary.total_remaining_minutes == 120 + 100
    assert summary.items[1].remaining_minutes == 100


def test_all_watched_is_empty_for_session():
    with pytest.raises(AppError) as exc:
        plan_session([movie(runtime=80, progress=80)], 40)
    assert exc.value.code == "QUEUE_EMPTY"
