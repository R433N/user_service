import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from user_service.api import app
from user_service.models.user import get_user_repository


# Minimal mock repository
class SimpleMockRepo:
    def __init__(self):
        self.users = {
            "Romina": {"name": "Romina", "email": "rom@example.com", "password": "1234"}
        }

    async def delete(self, name):
        if name in self.users:
            del self.users[name]
            return True
        return False


@pytest.fixture(scope="module", autouse=True)
# Test setup to override the user repository with a mock
def mock_user_repo():

    app.dependency_overrides[get_user_repository] = lambda: SimpleMockRepo()


# Test cases for delete_user endpoint
def test_delete_user_success():
    client = TestClient(app)
    response = client.post(
        "/users/delete",
        json={"name": "Romina", "email": "rom@example.com", "password": "1234"},
    )
    assert response.status_code == 200
    assert "deleted successfully" in response.json()["detail"]


# Test case for deleting a non-existent user
def test_delete_user_not_found():
    client = TestClient(app)
    response = client.post(
        "/users/delete",
        json={"name": "Unknown", "email": "unknown@example.com", "password": "pass"},
    )
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]
