import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock
import uuid
from types import SimpleNamespace
from user_service.api import app, get_friendship_repository
from datetime import datetime, timezone
from user_service.api import require_token

sent_timestamp = datetime.now(timezone.utc)

client = TestClient(app)

# Mock friendship object returned by send_request
def make_mock_friendship():
    return SimpleNamespace(
        id=uuid.uuid4(),
        requester_id=uuid.uuid4(),
        addressee_id=uuid.uuid4(),
        status="pending",
        sent_timestamp = datetime.now(timezone.utc)

    )

# Mock repository
class MockFriendshipRepository:
    
    def __init__(self):
        # Mock send_request
        async def send_request(requester_id, addressee_id):
            return SimpleNamespace(
                id=uuid.uuid4(),
                # IDs
                requester_id=requester_id,    
                addressee_id=addressee_id,    
                status="pending",   # The status
                sent_timestamp=datetime.now(timezone.utc)   # The timestamp
            )
        # Mock delete_request
        async def delete_request(requester_id, addressee_id):
           
            # Return False if IDs are not existing
            return False
        self.send_request = AsyncMock(side_effect=send_request)
        self.get_pending_requests = AsyncMock(return_value=[])
        self.accept_request = AsyncMock()
        self.delete_request = AsyncMock(side_effect=delete_request)

# Use the mock repository in tests
app.dependency_overrides[get_friendship_repository] = lambda: MockFriendshipRepository()


# Tests

# Test the create_friend_request endpoint (POST)
# Test the case where a friend request is successfully created
def test_create_friend_request():
    user_id = str(uuid.uuid4())    # Generate a random user ID
    data = {"to": str(uuid.uuid4())}    # Generate a random ID to send request to
    headers = {"Authorization": f"Bearer {user_id}"}
    response = client.post(f"/v2/users/{user_id}/friend-requests/", json=data, headers=headers)  # Make POST request
    assert response.status_code == 200   # Check for success
    assert "friendship_id" in response.json()   # Check response


# Test the get_friend_requests endpoint (GET)
# Test the case where no pending friend requests are found
def test_get_friend_requests_1():
    user_id = str(uuid.uuid4())    # Generate a random user ID
    # Test incoming requests
    response = client.get(f"/v2/users/{user_id}/friend-requests/?q=incoming")
    assert response.status_code == 404
    # Check for no pending requests message
    assert response.json()["detail"] == "No pending friend requests found"

# Test the case where pending friend requests are found
def test_get_friend_requests_2():
    user_id = str(uuid.uuid4())  # Generate a random user ID
    # Test outgoing requests
    response = client.get(f"/v2/users/{user_id}/friend-requests/?q=outgoing")
    assert response.status_code in (200, 404)
    if response.status_code == 200:
        # Check that friend_requests key is in the response
        assert "friend_requests" in response.json()

# Test the update_friend_request endpoint (PUT)
# Test the case where a friend request is accepted
def test_update_friend_request_accept():
    user_id = str(uuid.uuid4())      # Generate a random user ID
    other_id = str(uuid.uuid4())     # Generate a random ID of the user who sent the request
    headers = {"Authorization": f"Bearer {user_id}"} ####################
    data = {"action": "accept"}      # Action to accept the request
    # Make PUT request to accept the friend request
    response = client.put(f"/v2/users/{user_id}/friend-requests/{other_id}", json=data, headers=headers)
    assert response.status_code == 200
    # Check for success message
    assert response.json()["detail"] == "Friend request accepted"

# Test the case where a friend request is rejected
def test_update_friend_request_reject():
    user_id = str(uuid.uuid4())      # Generate a random user ID
    other_id = str(uuid.uuid4())     # Generate a random ID of the user who sent the request
    headers = {"Authorization": f"Bearer {user_id}"}
    data = {"action": "reject"}      # Action to reject the request
    # Make PUT request to reject the friend request 
    response = client.put(f"/v2/users/{user_id}/friend-requests/{other_id}", json=data, headers=headers)
    assert response.status_code == 200
    # Check for rejection message
    assert response.json()["detail"] == "Friend request rejected"

# Test the delete_friend_request endpoint (DELETE)
# Test deleting a friend request that exists twice
def test_delete_friend_request_1():
    
    user_id = str(uuid.uuid4())    # Generate a random user ID
    other_id = str(uuid.uuid4())   # Generate a random ID of the user who sent the request
    headers = {"Authorization": f"Bearer {user_id}"}

    # First delete attempt for a user
    first_response = client.delete(f"/v2/users/{user_id}/friend-requests/{other_id}", headers=headers)
    # The first response can be either 200 (if it existed) or 404 (if it didn't)
    assert first_response.status_code in (200, 404)

    # Second delete attempt should fail if the first one succeeded
    second_response = client.delete(f"/v2/users/{user_id}/friend-requests/{other_id}", headers=headers)
    # The second response should be 404 since the request no longer exist
    assert second_response.status_code == 404
    # Check for "not found" message
    assert second_response.json()["detail"] == "Friend request not found"

# Test deleting a friend request that does not exist
def test_delete_friend_request_two():
    requester_id = str(uuid.uuid4())   # Generate a random requester ID
    addressee_id = str(uuid.uuid4())   # Generate a random addressee ID
    headers = {"Authorization": f"Bearer {requester_id}"}

    # Attempt to delete a friend request that doesn't exist
    response = client.delete(f"/v2/users/{requester_id}/friend-requests/{addressee_id}", headers=headers)

    # It should return 404 because the request doesn't exist
    assert response.status_code == 404
    assert response.json()["detail"] == "Friend request not found"


