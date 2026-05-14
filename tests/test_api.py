from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def reset():
    client.post("/__test__/reset")


def test_operate_add():
    reset()
    response = client.post("/operate", json={"a": 10, "b": 5, "op": "add"})
    assert response.status_code == 200
    assert response.json()["result"] == 15


def test_batch_endpoint():
    reset()
    response = client.post(
        "/operate/batch",
        json=[
            {"a": 10, "b": 5, "op": "add"},
            {"a": 10, "b": 5, "op": "sub"},
            {"a": 10, "b": 5, "op": "mul"},
        ],
    )
    assert response.status_code == 200
    assert [item["result"] for item in response.json()] == [15, 5, 50]


def test_rate_limit():
    reset()
    for _ in range(5):
        response = client.post("/operate", json={"a": 1, "b": 1, "op": "add"})
        assert response.status_code == 200

    response = client.post("/operate", json={"a": 1, "b": 1, "op": "add"})
    assert response.status_code == 429


def test_idempotency_key():
    reset()
    headers = {"X-Idempotency-Key": "same-request-1"}

    first = client.post("/operate", json={"a": 2, "b": 3, "op": "add"}, headers=headers)
    second = client.post("/operate", json={"a": 100, "b": 100, "op": "add"}, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert second.json()["result"] == 5


def test_retry_demo_success():
    reset()
    response = client.post("/retry-demo", json={"request_id": "retry-test", "fail_times": 2})
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["attempts"] == 3
