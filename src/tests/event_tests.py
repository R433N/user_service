from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.event_service.event_routes import router

app = FastAPI()
app.include_router(router)

client = TestClient(app)

def test_create_event():
    event = {
        "when": "2025-10-15 13:32:22",
        "source": "http://localhost/blog/some-post",
        "type": "text-highlight",
        "payload": {"content": "something"},
        "user": "1234"
    }
    response = client.post("/v2/events/", json=event)
    assert response.status_code == 200
    assert response.json()["message"] == "Event created successfully"

def test_get_event_filter_by_type():
    response = client.get("/v2/events/?type=text-highlight")
    assert response.status_code == 200

def test_user_null_value():
    event = {
        "when": "2025-10-15 13:32:22",
        "source": "http://localhost/blog/some-post",
        "type": "link-out",
        "payload": {"url": "http://example.com"},
        "user": None
    }
    response = client.post("/v2/events/", json=event)
    assert response.status_code == 200
    assert response.json()["message"] == "Event created successfully"
