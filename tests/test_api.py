def register_and_login(client, username="alice", password="secret1"):
    created = client.post("/api/auth/register", json={"username": username, "password": password})
    assert created.status_code == 201, created.text
    logged = client.post("/api/auth/login", json={"username": username, "password": password})
    assert logged.status_code == 200, logged.text
    return {"Authorization": "Bearer " + logged.json()["access_token"]}


def test_health_and_index(client):
    assert client.get("/api/health").json()["status"] == "ok"
    page = client.get("/")
    assert page.status_code == 200
    assert "Очередь просмотра" in page.text


def test_register_duplicate_and_bad_password(client):
    headers = register_and_login(client)
    me = client.get("/api/auth/me", headers=headers)
    assert me.json()["username"] == "alice"

    again = client.post("/api/auth/register", json={"username": "alice", "password": "secret1"})
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "USERNAME_TAKEN"

    bad = client.post("/api/auth/login", json={"username": "alice", "password": "wrong"})
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "AUTH_INVALID"

    weak = client.post("/api/auth/register", json={"username": "борис", "password": "secret1"})
    assert weak.status_code == 422
    assert weak.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "Проверьте введённые данные" in weak.json()["error"]["message"]


def test_queue_isolated_and_plan(client):
    alice = register_and_login(client, "alice")
    bob = register_and_login(client, "bob")

    denied = client.get("/api/queue")
    assert denied.status_code == 401
    assert denied.json()["error"]["code"] == "UNAUTHORIZED"

    incomplete = client.post(
        "/api/queue",
        json={"title": "Без данных", "type": "series"},
        headers=alice,
    )
    assert incomplete.status_code == 422
    assert incomplete.json()["error"]["code"] == "MEDIA_INCOMPLETE"

    show = client.post(
        "/api/queue",
        json={"title": "Сериал", "type": "series", "episode_count": 3, "avg_episode_minutes": 40, "year": "2020"},
        headers=alice,
    )
    film = client.post(
        "/api/queue",
        json={"title": "Фильм", "type": "movie", "runtime_minutes": 120},
        headers=alice,
    )
    assert show.status_code == 201, show.text
    assert film.status_code == 201, film.text
    show_id = show.json()["id"]
    film_id = film.json()["id"]

    assert client.get("/api/queue", headers=bob).json() == []

    hidden = client.delete(f"/api/queue/{show_id}", headers=bob)
    assert hidden.status_code == 404

    plan = client.post("/api/plan/session", json={"available_minutes": 90}, headers=alice)
    assert plan.status_code == 200, plan.text
    body = plan.json()
    assert body["total_remaining_minutes"] == 240
    assert body["segments"][0]["full_episodes"] == 2
    assert body["segments"][0]["partial_episode_minutes"] == 10

    empty = client.post("/api/plan/session", json={"available_minutes": 30}, headers=bob)
    assert empty.status_code == 400
    assert empty.json()["error"]["code"] == "QUEUE_EMPTY"

    reordered = client.put("/api/queue/reorder", json={"ids": [film_id, show_id]}, headers=alice)
    assert reordered.status_code == 200
    assert [item["id"] for item in reordered.json()] == [film_id, show_id]

    summary = client.get("/api/plan/summary", headers=alice)
    assert summary.json()["total_remaining_minutes"] == 240


def test_mark_done_and_progress_error(client):
    headers = register_and_login(client, "cara")
    created = client.post(
        "/api/queue",
        json={"title": "Короткий", "type": "movie", "runtime_minutes": 50},
        headers=headers,
    )
    item_id = created.json()["id"]
    too_far = client.patch(f"/api/queue/{item_id}", json={"progress_minutes": 80}, headers=headers)
    assert too_far.status_code == 422
    assert "длительности" in too_far.json()["error"]["message"]

    done = client.patch(f"/api/queue/{item_id}", json={"status": "done"}, headers=headers)
    assert done.status_code == 200
    assert done.json()["status"] == "done"
    assert done.json()["remaining_minutes"] == 0
