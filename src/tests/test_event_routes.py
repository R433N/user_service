from fastapi.testclient import TestClient
from src.event_service.event_routes import router
from datetime import datetime
from unittest.mock import AsyncMock, patch
from fastapi import FastAPI

# Build FastAPI test app
app = FastAPI()
app.include_router(router)

client = TestClient(app)

def test_create_event_success():
    """Test successful event creation route"""
    mock_repo = AsyncMock()
    mock_repo.create_event.return_value = {
        "message": "TestUser + clicked link: + 'click'"
    }

    with patch("src.event_service.event_routes.EventRepository", return_value=mock_repo):
        response = client.post(
            "/v2/events/",
            json={
                "when": datetime.now().isoformat(),
                "source": "test_source",
                "type": "link-out",
                "payload": {"url": "click"},
                "user": "TestUser",
            },
        )

    assert response.status_code == 200
    assert "clicked link" in response.text


