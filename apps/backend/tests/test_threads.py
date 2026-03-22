import uuid


def test_create_thread(client):
    resp = client.post("/api/threads/", json={"title": "Test Thread"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Test Thread"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_thread_no_title(client):
    resp = client.post("/api/threads/", json={})
    assert resp.status_code == 201
    assert resp.json()["title"] is None


def test_list_threads_empty(client):
    resp = client.get("/api/threads/")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_threads(client):
    client.post("/api/threads/", json={"title": "Thread 1"})
    client.post("/api/threads/", json={"title": "Thread 2"})
    resp = client.get("/api/threads/")
    assert resp.status_code == 200
    threads = resp.json()
    assert len(threads) == 2


def test_get_thread(client):
    create_resp = client.post("/api/threads/", json={"title": "My Thread"})
    thread_id = create_resp.json()["id"]

    resp = client.get(f"/api/threads/{thread_id}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "My Thread"


def test_get_thread_not_found(client):
    fake_id = str(uuid.uuid4())
    resp = client.get(f"/api/threads/{fake_id}")
    assert resp.status_code == 404


def test_create_message(client):
    create_resp = client.post("/api/threads/", json={"title": "Chat"})
    thread_id = create_resp.json()["id"]

    resp = client.post(
        f"/api/threads/{thread_id}/messages",
        json={"role": "user", "content": "Hello"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["role"] == "user"
    assert data["content"] == "Hello"
    assert data["thread_id"] == thread_id


def test_create_message_thread_not_found(client):
    fake_id = str(uuid.uuid4())
    resp = client.post(
        f"/api/threads/{fake_id}/messages",
        json={"role": "user", "content": "Hello"},
    )
    assert resp.status_code == 404


def test_list_artifacts_empty(client):
    create_resp = client.post("/api/threads/", json={"title": "Art"})
    thread_id = create_resp.json()["id"]

    resp = client.get(f"/api/threads/{thread_id}/artifacts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_artifacts_thread_not_found(client):
    fake_id = str(uuid.uuid4())
    resp = client.get(f"/api/threads/{fake_id}/artifacts")
    assert resp.status_code == 404
