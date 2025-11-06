from fastapi.testclient import TestClient
from unittest.mock import AsyncMock
import uuid
from types import SimpleNamespace
from user_service.api import app, create_user, get_friendship_repository
from datetime import datetime, timezone
from user_service.models.token import get_token_repository, TokenRepository
from user_service.models.friendships import (
    get_friendship_repository,
    FriendshipRepository,
)
import os

sent_timestamp = datetime.now(timezone.utc)

client = TestClient(app)
os.environ["DATABASE_HOST"] = "localhost"
os.environ["DATABASE_USER"] = "test"
os.environ["DATABASE_PASSWORD"] = "test"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"


# Mock friendship object returned by send_request
def make_mock_friendship():
    return SimpleNamespace(
        id=uuid.uuid4(),
        requester_id=uuid.uuid4(),
        addressee_id=uuid.uuid4(),
        status="pending",
        sent_timestamp=datetime.now(timezone.utc),
    )


class FakeTokenRepo:
    def use_token(self, jwt: str, ip: str, consume: bool):
        return None


class DummyFriendship:
    def __init__(self, requester_id: str, addressee_id: str):
        self.id = uuid.uuid4()
        self.requester_id = uuid.UUID(requester_id)
        self.addressee_id = uuid.UUID(addressee_id)
        self.sent_timestamp = datetime.now(timezone.utc)
        self.status = "pending"


class FakeFriendshipRepo:
    async def send_request(self, requester_id: uuid.UUID, addressee_id: uuid.UUID):
        return DummyFriendship(str(requester_id), str(addressee_id))

    async def accept_request(self, other_id, user_id):
        return None  # no-op

    async def delete_request(self, other_id, user_id):
        return None  # no-op


app.dependency_overrides[get_token_repository] = lambda: FakeTokenRepo()
app.dependency_overrides[get_friendship_repository] = lambda: FakeFriendshipRepo()
client = TestClient(app)

# Tests


def test_create_friend_request():
    from_user_id = str(uuid.uuid4())
    to_user_id = str(uuid.uuid4())

    payload = {
        "token": {"jwt": "test.jwt"},
        "request": {"to": to_user_id},
    }

    res = client.post(
        f"/v2/users/{from_user_id}/friend-requests/",
        json=payload,
    )

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["from"] == from_user_id
    assert body["to"] == to_user_id
    assert "friendship_id" in body
    assert "sent_timestamp" in body
    assert "status" in body


# Test the case where pending friend requests are found
def test_get_friend_requests_2():
    user_id = str(uuid.uuid4())  # Generate a random user ID
    # Test outgoing requests
    response = client.get(f"/v2/users/{user_id}/friend-requests/?q=outgoing")
    assert response.status_code in (200, 400)
    if response.status_code == 200:
        # Check that friend_requests key is in the response
        assert "friend_requests" in response.json()
