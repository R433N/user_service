import pytest
from unittest.mock import patch, MagicMock
from src.event_service.user_analytics import analytics_session_tracker as tracker

@pytest.fixture
def mock_redis():
    with patch("src.event_service.user_analytics.analytics_session_tracker.get_redis_client") as mock:
        client = MagicMock()
        mock.return_value = client
        yield client

def test_record_event_start(mock_redis):
    user_id = "user1"
    tracker.record_event_start(user_id)
    mock_redis.setex.assert_called_once()
    mock_redis.sadd.assert_called_once_with(tracker.ACTIVE_USERS, user_id)

def test_user_still_active_true(mock_redis):
    user_id = "user2"
    mock_redis.sismember.return_value = True
    assert tracker.user_still_active(user_id) is True
    mock_redis.sismember.assert_called_once_with(tracker.ACTIVE_USERS, user_id)

def test_user_still_active_false(mock_redis):
    user_id = "user3"
    mock_redis.sismember.return_value = False
    assert tracker.user_still_active(user_id) is False

def test_remove_inactive(mock_redis):
    mock_redis.smembers.return_value = ["user1", "user2"]
    mock_redis.exists.side_effect = [False, True]
    tracker.remove_inactive(None)
    mock_redis.srem.assert_called_once_with(tracker.ACTIVE_USERS, "user1")

def test_get_active_users(mock_redis):
    mock_redis.smembers.return_value = ["user1", "user2"]
    users = tracker.get_active_users()
    assert users == ["user1", "user2"]

def test_get_active_users_count(mock_redis):
    with patch.object(tracker, "remove_inactive") as mock_remove:
        mock_redis.scard.return_value = 5
        count = tracker.get_active_users_count()
        mock_remove.assert_called_once_with(None)
        assert count == 5
