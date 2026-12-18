from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_create_and_filter_note():
    create_res = client.post(
        "/notes",
        json={
            "course": "esof401",
            "title": "Docker basics",
            "content": "Containers package code with its dependencies.",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["course"] == "ESOF401"

    get_res = client.get(f"/notes/{created['id']}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Docker basics"

    filtered = client.get("/notes", params={"course": "eSoF401"})
    assert filtered.status_code == 200
    assert created in filtered.json()
    assert client.get("/notes", params={"course": "OTHER"}).json() == []


def test_delete_note():
    res = client.post(
        "/notes",
        json={"course": "MATH101", "title": "Vectors", "content": "Dot product"},
    )
    assert res.status_code == 201
    note_id = res.json()["id"]

    deleted = client.delete(f"/notes/{note_id}")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted_id": note_id}
    assert client.get(f"/notes/{note_id}").status_code == 404


def test_empty_title_rejected():
    res = client.post(
        "/notes",
        json={"course": "ESOF401", "title": "  ", "content": "test"},
    )
    assert res.status_code == 400


def test_missing_note_returns_404():
    res = client.get("/notes/9999")
    assert res.status_code == 404


def test_error_endpoint_returns_500():
    res = client.get("/test-error")
    assert res.status_code == 500
