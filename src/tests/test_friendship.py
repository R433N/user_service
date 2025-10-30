import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import uuid
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from user_service.api import app

@pytest.fixture
def client():

    return TestClient(app)

@pytest.fixture(autouse=True)
def patch_repo():
    # Patch the UserRepository used in the API with a mock
    with patch("user_service.models.user.UserRepository") as MockRepo:
        mock_repo = AsyncMock()
        mock_repo.list_friends.return_value = [
            {"id": str(uuid.uuid4()), "name": "Romina"}
        ]
        mock_repo.send_friend_request.return_value = None
        mock_repo.accept_friend_request.return_value = None
        MockRepo.return_value = mock_repo
        yield

# Test case for friend request sending
def test_send_friend_request(client):
    response = client.post("/friend-request/", params={
        "requester_id": str(uuid.uuid4()),
        "addressee_id": str(uuid.uuid4())
    })
    assert response.status_code in (200, 201)

# Test case for friend request acceptance
def test_accept_friend_request(client):
    response = client.post("/friend-request/accept/", params={
        "requester_id": str(uuid.uuid4()),
        "addressee_id": str(uuid.uuid4())
    })
    assert response.status_code in (200, 201)




