import pytest
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock
from fastapi.testclient import TestClient
import json
import os

from src.user_service.api import app, get_user_repository, get_friendship_repository


# Mock Repositories
# Clases to simulate user and friendship repositories
class MockUserRepo:
    def __init__(self):
        # Define some mock users
        self.users = {
            "Romina": {
                "id": str(uuid.uuid4()),
                "name": "Romina",
                "email": "rom@example.com",
                "password": "1234",
                "tier": "1",
            },
            "Alice": {
                "id": str(uuid.uuid4()),
                "name": "Alice",
                "email": "alice@example.com",
                "password": "abcd",
                "tier": "1",
            },
        }

    # Method to get user by ID
    async def get_by_user_id(self, user_id):
        for user in self.users.values():
            if user["id"] == user_id:
                return SimpleNamespace(**user)
        return None

    # Method to get user by name
    async def get_by_name(self, name):
        user = self.users.get(name)
        return SimpleNamespace(**user) if user else None


# Mock Friendship Repository
class MockFriendshipRepo:
    def __init__(self):
        self.friendships = []

        # Define mock methods
        async def list_friends(user_id):
            result = []
            for f in self.friendships:
                if f["requester_id"] == user_id or f["addressee_id"] == user_id:
                    result.append(SimpleNamespace(**f))
            return result

        # Get friendship by user IDs
        async def get_friend_by_id(user_id, friend_id):
            for f in self.friendships:
                if (
                    f["requester_id"] == user_id and f["addressee_id"] == friend_id
                ) or (f["requester_id"] == friend_id and f["addressee_id"] == user_id):
                    return SimpleNamespace(**f)
            return None

        # Get friendship by friends name
        async def get_friend_by_name(user_id, friend_name):
            for f in self.friendships:
                if (
                    f["requester_name"] == friend_name
                    or f["addressee_name"] == friend_name
                ):
                    return SimpleNamespace(**f)
            return None

        # Delete friendship
        async def delete_friendship(user_id, friend_id):
            for f in self.friendships:
                if (
                    f["requester_id"] == user_id and f["addressee_id"] == friend_id
                ) or (f["requester_id"] == friend_id and f["addressee_id"] == user_id):
                    self.friendships.remove(f)
                    return True
            return False

        self.list_friends = AsyncMock(side_effect=list_friends)
        self.get_friend_by_id = AsyncMock(side_effect=get_friend_by_id)
        self.get_friend_by_name = AsyncMock(side_effect=get_friend_by_name)
        self.delete_friendship = AsyncMock(side_effect=delete_friendship)


# Dependency overrides for tests
@pytest.fixture(scope="module", autouse=True)
def override_dependencies():
    app.dependency_overrides[get_user_repository] = lambda: MockUserRepo()
    app.dependency_overrides[get_friendship_repository] = lambda: MockFriendshipRepo()


client = TestClient(app)
os.environ["DATABASE_HOST"] = "localhost"
os.environ["DATABASE_USER"] = "test"
os.environ["DATABASE_PASSWORD"] = "test"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"


# Test cases
# Test listing friends when it's empty
def test_list_friends_empty():
    """Check that the endpoint returns 200 and an empty list for friends."""
    # Define a fake user ID
    fake_user_id = "00000000-0000-0000-0000-000000000000"

    # Make the request
    response = client.get(f"/v2/users/{fake_user_id}/friends/")

    # The user does not exist, so it should return 404
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


# Test getting a friend by "name" when not found
def test_get_friend_by_name():
    user_id = MockUserRepo().users["Romina"]["id"]
    response = client.get(f"/v2/users/{user_id}/friends/by-name/Unknown")
    assert response.status_code == 404


# Test getting a friend by "ID" when not found
def test_get_friend_by_id():
    user_id = MockUserRepo().users["Romina"]["id"]
    friend_id = MockUserRepo().users["Alice"]["id"]
    response = client.get(
        f"/v2/users/{user_id}/friends/{friend_id}",
    )
    assert response.status_code == 404


# Test deleting a friend by "name" when not found
def test_delete_friend_by_name():
    user_id = MockUserRepo().users["Romina"]["id"]
    response = client.request(
        "DELETE", f"/v2/users/{user_id}/friends/by-name/Alice", json={"jwt": "string"}
    )
    assert response.status_code == 200


# Test deleting a friend by "ID" when not found
def test_delete_friend_by_id():
    user_id = MockUserRepo().users["Romina"]["id"]
    friend_id = MockUserRepo().users["Alice"]["id"]
    headers = {"Authorization": f"Bearer {user_id}"}
    response = client.delete(
        f"/v2/users/{user_id}/friends/{friend_id}", headers=headers
    )
    assert response.status_code == 422
