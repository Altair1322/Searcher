# -*- coding: utf-8 -*-
"""Смоук + функциональный прогон API (позитив / негатив)."""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, field

import httpx

BASE = "http://127.0.0.1:8765"


@dataclass
class Result:
    case_id: str
    title: str
    kind: str  # smoke | positive | negative
    ok: bool
    detail: str = ""


@dataclass
class Suite:
    results: list[Result] = field(default_factory=list)

    def add(self, case_id: str, title: str, kind: str, ok: bool, detail: str = ""):
        self.results.append(Result(case_id, title, kind, ok, detail))
        mark = "PASS" if ok else "FAIL"
        print(f"[{mark}] {case_id}: {title}" + (f" — {detail}" if detail else ""))

    @property
    def failed(self) -> list[Result]:
        return [r for r in self.results if not r.ok]


def wait_ready(client: httpx.Client, timeout: float = 15.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            r = client.get("/api/health")
            if r.status_code == 200 and r.json().get("status") == "ok":
                return True
        except httpx.HTTPError:
            pass
        time.sleep(0.3)
    return False


def err(data) -> dict:
    if isinstance(data, dict):
        return data.get("error") or {}
    return {}


def main() -> int:
    suite = Suite()
    suffix = str(int(time.time()))[-6:]
    user_a = f"qa_a_{suffix}"
    user_b = f"qa_b_{suffix}"
    password = "QaPass1"

    with httpx.Client(base_url=BASE, timeout=20.0) as client:
        if not wait_ready(client):
            print("Сервер не ответил на /api/health")
            return 2

        # --- SMOKE ---
        r = client.get("/api/health")
        suite.add("SM-01", "Healthcheck", "smoke", r.status_code == 200 and r.json().get("status") == "ok", r.text[:120])

        r = client.get("/")
        suite.add("SM-02", "UI index отдаётся", "smoke", r.status_code == 200 and "Очередь просмотра" in r.text)

        r = client.get("/static/app.js")
        suite.add("SM-03", "Статика app.js", "smoke", r.status_code == 200 and "watchqueue_token" in r.text)

        # --- AUTH positive ---
        r = client.post("/api/auth/register", json={"username": user_a, "password": password})
        suite.add("AUTH-P01", "Регистрация пользователя A", "positive", r.status_code == 201 and r.json().get("username") == user_a, r.text[:160])

        r = client.post("/api/auth/login", json={"username": user_a, "password": password})
        token_a = r.json().get("access_token") if r.status_code == 200 else None
        suite.add("AUTH-P02", "Логин A", "positive", bool(token_a), r.text[:160])
        headers_a = {"Authorization": f"Bearer {token_a}"} if token_a else {}

        r = client.get("/api/auth/me", headers=headers_a)
        suite.add("AUTH-P03", "Профиль /me", "positive", r.status_code == 200 and r.json().get("username") == user_a, r.text[:160])

        r = client.post("/api/auth/register", json={"username": user_b, "password": password})
        suite.add("AUTH-P04", "Регистрация пользователя B", "positive", r.status_code == 201)
        r = client.post("/api/auth/login", json={"username": user_b, "password": password})
        token_b = r.json().get("access_token") if r.status_code == 200 else None
        headers_b = {"Authorization": f"Bearer {token_b}"} if token_b else {}
        suite.add("AUTH-P05", "Логин B", "positive", bool(token_b))

        # --- AUTH negative ---
        r = client.post("/api/auth/register", json={"username": user_a, "password": password})
        suite.add(
            "AUTH-N01",
            "Дубликат username",
            "negative",
            r.status_code == 409 and err(r.json()).get("code") == "USERNAME_TAKEN",
            r.text[:160],
        )

        r = client.post("/api/auth/login", json={"username": user_a, "password": "wrong"})
        suite.add(
            "AUTH-N02",
            "Неверный пароль",
            "negative",
            r.status_code == 401 and err(r.json()).get("code") == "AUTH_INVALID",
            r.text[:160],
        )

        r = client.post("/api/auth/register", json={"username": "борис", "password": password})
        suite.add(
            "AUTH-N03",
            "Кириллица в username",
            "negative",
            r.status_code == 422 and err(r.json()).get("code") == "VALIDATION_ERROR",
            r.text[:200],
        )

        r = client.get("/api/queue")
        suite.add(
            "AUTH-N04",
            "Очередь без токена",
            "negative",
            r.status_code == 401 and err(r.json()).get("code") == "UNAUTHORIZED",
            r.text[:160],
        )

        r = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
        suite.add(
            "AUTH-N05",
            "Битый JWT",
            "negative",
            r.status_code == 401 and err(r.json()).get("code") == "UNAUTHORIZED",
            r.text[:160],
        )

        # --- MOVIES ---
        r = client.get("/api/movies/search", params={"q": "matrix"}, headers=headers_a)
        search_ok = r.status_code == 200 and isinstance(r.json(), list) and len(r.json()) > 0
        search_hits = r.json() if r.status_code == 200 else []
        suite.add(
            "MOV-P01",
            "Поиск OMDb matrix",
            "positive",
            search_ok,
            f"status={r.status_code}, count={len(search_hits) if isinstance(search_hits, list) else 'n/a'}, body={r.text[:180]}",
        )

        r = client.get("/api/movies/search", params={"q": ""}, headers=headers_a)
        suite.add(
            "MOV-N01",
            "Пустой поисковый запрос",
            "negative",
            r.status_code == 422 and err(r.json()).get("code") in {"VALIDATION_ERROR", "VALIDATION_ERROR"} or (
                r.status_code == 422 and "Введите" in (err(r.json()).get("message") or "")
            ) or (r.status_code == 422),
            r.text[:200],
        )
        # refine empty query assertion
        suite.results[-1].ok = r.status_code == 422 and (
            err(r.json()).get("code") in {"VALIDATION_ERROR"} or "Введите" in (err(r.json()).get("message") or r.text)
        )

        r = client.get("/api/movies/search", params={"q": "zzzzzzqqqxxxyyy123"}, headers=headers_a)
        suite.add(
            "MOV-N02",
            "Ничего не найдено",
            "negative",
            r.status_code == 404 and err(r.json()).get("code") == "MOVIE_NOT_FOUND",
            r.text[:200],
        )

        # --- QUEUE positive ---
        movie_payload = {
            "title": f"Smoke Film {suffix}",
            "type": "movie",
            "year": "1999",
            "runtime_minutes": 120,
        }
        r = client.post("/api/queue", json=movie_payload, headers=headers_a)
        movie_item = r.json() if r.status_code == 201 else {}
        suite.add(
            "QUE-P01",
            "Ручное добавление фильма",
            "positive",
            r.status_code == 201 and movie_item.get("remaining_minutes") == 120,
            r.text[:200],
        )

        series_payload = {
            "title": f"Smoke Series {suffix}",
            "type": "series",
            "year": "2020",
            "episode_count": 3,
            "avg_episode_minutes": 40,
        }
        r = client.post("/api/queue", json=series_payload, headers=headers_a)
        series_item = r.json() if r.status_code == 201 else {}
        suite.add(
            "QUE-P02",
            "Ручное добавление сериала",
            "positive",
            r.status_code == 201 and series_item.get("remaining_minutes") == 120,
            r.text[:200],
        )

        external_id = None
        if search_hits:
            for hit in search_hits:
                if hit.get("type") == "movie" and hit.get("external_id"):
                    external_id = hit["external_id"]
                    break
            if not external_id:
                external_id = search_hits[0].get("external_id")

        if external_id:
            r = client.post("/api/queue", json={"external_id": external_id}, headers=headers_a)
            # movie from OMDb may succeed; series without episode data should fail MEDIA_INCOMPLETE
            ok = r.status_code in {201, 422}
            detail = r.text[:220]
            if r.status_code == 201:
                ok = True
            elif r.status_code == 422 and err(r.json()).get("code") == "MEDIA_INCOMPLETE":
                # try with episode fields if series
                ok = True
                detail = "MEDIA_INCOMPLETE as expected for incomplete series/movie metadata; " + detail
                r2 = client.post(
                    "/api/queue",
                    json={
                        "external_id": external_id,
                        "runtime_minutes": 136,
                        "episode_count": 10,
                        "avg_episode_minutes": 45,
                    },
                    headers=headers_a,
                )
                if r2.status_code == 201:
                    detail += " | retry with manual fields: 201"
                else:
                    ok = False
                    detail += f" | retry failed: {r2.text[:160]}"
            else:
                ok = False
            suite.add("QUE-P03", "Добавление из поиска OMDb", "positive", ok, detail)
        else:
            suite.add("QUE-P03", "Добавление из поиска OMDb", "positive", False, "Нет external_id из поиска")

        r = client.get("/api/queue", headers=headers_a)
        queue_a = r.json() if r.status_code == 200 else []
        suite.add(
            "QUE-P04",
            "Список очереди A",
            "positive",
            r.status_code == 200 and isinstance(queue_a, list) and len(queue_a) >= 2,
            f"count={len(queue_a) if isinstance(queue_a, list) else 0}",
        )

        # reorder
        if len(queue_a) >= 2:
            ids = [item["id"] for item in queue_a]
            new_ids = list(reversed(ids))
            r = client.put("/api/queue/reorder", json={"ids": new_ids}, headers=headers_a)
            reordered = r.json() if r.status_code == 200 else []
            suite.add(
                "QUE-P05",
                "Смена порядка очереди",
                "positive",
                r.status_code == 200 and [i["id"] for i in reordered] == new_ids,
                r.text[:160],
            )
            # restore original order for predictable plan tests later
            client.put("/api/queue/reorder", json={"ids": ids}, headers=headers_a)
        else:
            suite.add("QUE-P05", "Смена порядка очереди", "positive", False, "Недостаточно элементов")

        # progress update
        if movie_item.get("id"):
            r = client.patch(
                f"/api/queue/{movie_item['id']}",
                json={"progress_minutes": 30},
                headers=headers_a,
            )
            body = r.json() if r.status_code == 200 else {}
            suite.add(
                "QUE-P06",
                "Обновление прогресса фильма",
                "positive",
                r.status_code == 200 and body.get("remaining_minutes") == 90 and body.get("status") == "watching",
                r.text[:200],
            )
        else:
            suite.add("QUE-P06", "Обновление прогресса фильма", "positive", False, "Нет movie_item")

        # --- QUEUE negative ---
        r = client.post("/api/queue", json={"title": "Bad Series", "type": "series"}, headers=headers_a)
        suite.add(
            "QUE-N01",
            "Сериал без длительности серий",
            "negative",
            r.status_code == 422 and err(r.json()).get("code") == "MEDIA_INCOMPLETE",
            r.text[:200],
        )

        r = client.post("/api/queue", json={"title": "Bad Movie", "type": "movie"}, headers=headers_a)
        suite.add(
            "QUE-N02",
            "Фильм без runtime",
            "negative",
            r.status_code == 422 and err(r.json()).get("code") == "MEDIA_INCOMPLETE",
            r.text[:200],
        )

        if movie_item.get("id"):
            r = client.patch(
                f"/api/queue/{movie_item['id']}",
                json={"progress_minutes": 9999},
                headers=headers_a,
            )
            suite.add(
                "QUE-N03",
                "Прогресс больше длительности",
                "negative",
                r.status_code == 422 and "длительн" in (err(r.json()).get("message") or "").lower(),
                r.text[:200],
            )
        else:
            suite.add("QUE-N03", "Прогресс больше длительности", "negative", False, "Нет movie_item")

        if series_item.get("id"):
            r = client.delete(f"/api/queue/{series_item['id']}", headers=headers_b)
            suite.add(
                "QUE-N04",
                "Удаление чужого элемента",
                "negative",
                r.status_code == 404 and err(r.json()).get("code") == "NOT_FOUND",
                r.text[:160],
            )
        else:
            suite.add("QUE-N04", "Удаление чужого элемента", "negative", False, "Нет series_item")

        r = client.get("/api/queue", headers=headers_b)
        suite.add(
            "QUE-N05",
            "Изоляция очереди B пустая",
            "negative",
            r.status_code == 200 and r.json() == [],
            r.text[:120],
        )

        r = client.put("/api/queue/reorder", json={"ids": [999999]}, headers=headers_a)
        suite.add(
            "QUE-N06",
            "Некорректный reorder",
            "negative",
            r.status_code == 422 and err(r.json()).get("code") == "INVALID_ORDER",
            r.text[:160],
        )

        # --- PLAN ---
        # Ensure known queue: film(120, progress maybe 30) + series(120)
        r = client.get("/api/queue", headers=headers_a)
        queue_now = r.json() if r.status_code == 200 else []

        r = client.get("/api/plan/summary", headers=headers_a)
        summary = r.json() if r.status_code == 200 else {}
        expected_total = sum(i.get("remaining_minutes") or 0 for i in queue_now if i.get("plannable"))
        suite.add(
            "PLAN-P01",
            "Сводка оставшегося времени",
            "positive",
            r.status_code == 200 and summary.get("total_remaining_minutes") == expected_total and expected_total > 0,
            f"summary={summary.get('total_remaining_minutes')}, expected={expected_total}",
        )

        r = client.post("/api/plan/session", json={"available_minutes": 90}, headers=headers_a)
        plan = r.json() if r.status_code == 200 else {}
        segs = plan.get("segments") or []
        suite.add(
            "PLAN-P02",
            "План на 90 минут",
            "positive",
            r.status_code == 200 and isinstance(segs, list) and len(segs) >= 1 and plan.get("total_remaining_minutes") == expected_total,
            json.dumps({"message": plan.get("message"), "segments": segs[:2]}, ensure_ascii=False)[:240],
        )

        r = client.post("/api/plan/session", json={"available_minutes": 100000}, headers=headers_a)
        plan_full = r.json() if r.status_code == 200 else {}
        suite.add(
            "PLAN-P03",
            "План когда очередь целиком влезает",
            "positive",
            r.status_code == 200 and plan_full.get("fits_in_session") is True,
            plan_full.get("message", "")[:160],
        )

        # mark done
        if movie_item.get("id"):
            r = client.patch(f"/api/queue/{movie_item['id']}", json={"status": "done"}, headers=headers_a)
            body = r.json() if r.status_code == 200 else {}
            suite.add(
                "QUE-P07",
                "Отметить фильм просмотренным",
                "positive",
                r.status_code == 200 and body.get("status") == "done" and body.get("remaining_minutes") == 0,
                r.text[:160],
            )

        r = client.post("/api/plan/session", json={"available_minutes": 30}, headers=headers_b)
        suite.add(
            "PLAN-N01",
            "План при пустой очереди",
            "negative",
            r.status_code == 400 and err(r.json()).get("code") == "QUEUE_EMPTY",
            r.text[:160],
        )

        r = client.post("/api/plan/session", json={"available_minutes": -1}, headers=headers_a)
        # may be validation 422 from pydantic ge=0, or INVALID_TIME 422 from scheduler
        code = err(r.json()).get("code")
        suite.add(
            "PLAN-N02",
            "Отрицательное свободное время",
            "negative",
            r.status_code == 422 and code in {"VALIDATION_ERROR", "INVALID_TIME"},
            r.text[:200],
        )

        # delete remaining owned item(s) smoke cleanup one item
        if series_item.get("id"):
            r = client.delete(f"/api/queue/{series_item['id']}", headers=headers_a)
            suite.add("QUE-P08", "Удаление своего элемента", "positive", r.status_code == 204, f"status={r.status_code}")

    # summary
    total = len(suite.results)
    passed = sum(1 for r in suite.results if r.ok)
    failed = total - passed
    print("\n========== SUMMARY ==========")
    print(f"Total: {total} | Passed: {passed} | Failed: {failed}")
    by_kind = {}
    for r in suite.results:
        by_kind.setdefault(r.kind, [0, 0])
        by_kind[r.kind][1] += 1
        if r.ok:
            by_kind[r.kind][0] += 1
    for kind, (ok_n, all_n) in by_kind.items():
        print(f"  {kind}: {ok_n}/{all_n}")
    if suite.failed:
        print("\nFAILED:")
        for r in suite.failed:
            print(f"  - {r.case_id}: {r.title} | {r.detail}")

    report = {
        "base": BASE,
        "total": total,
        "passed": passed,
        "failed": failed,
        "results": [r.__dict__ for r in suite.results],
    }
    out = Path = __import__("pathlib").Path(__file__).resolve().parent / "smoke_functional_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nJSON report: {out}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
