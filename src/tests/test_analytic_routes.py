import os
import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from fastapi import FastAPI
import redis
import src.event_service.user_analytics.analytics_config as config
from src.event_service.user_analytics import analytics_routes

app = FastAPI()
app.include_router(analytics_routes.router)
client = TestClient(app)

def test_redis_url_default():
    # Ensure REDIS_URL has the default if no env var is set
    with patch.dict(os.environ, {}, clear=True):
        assert config.REDIS_URL == "redis://localhost:6379/0"

def test_auth_ttl_seconds_default():
    # Ensure AUTH_TTL_SECONDS has default value if not set
    with patch.dict(os.environ, {}, clear=True):
        assert config.AUTH_TTL_SECONDS == 600

def test_get_redis_client_success():
    # Mock redis.from_url to return a mock client
    mock_client = AsyncMock()
    with patch("redis.from_url", return_value=mock_client):
        client = config.get_redis_client()
        assert client == mock_client

def test_get_redis_client_connection_error():
    # Mock redis.from_url to raise a ConnectionError
    with patch("redis.from_url", side_effect=redis.ConnectionError("fail")):
        client = config.get_redis_client()
        assert client is None

def test_get_analytics_today_success():
    mock_repo = AsyncMock()
    mock_repo.get_todays_stats.return_value = {"sessions": 5}

    with patch("src.event_service.user_analytics.analytics_routes.AnalyticsRepository", return_value=mock_repo):
        response = client.get("/v2/analytics")
        assert response.status_code == 200
        assert response.json() == {"sessions": 5}
        
def test_get_analytics_since_success():
    mock_repo = AsyncMock()
    mock_repo.get_analytics_since_date.return_value = {"sessions": 50}

    with patch("src.event_service.user_analytics.analytics_routes.AnalyticsRepository", return_value=mock_repo):
        response = client.get("/v2/analytics?since=2025-10-20")
        assert response.status_code == 200
        assert response.json() == {"sessions": 50}

def test_get_analytics_on_exception():
    mock_repo = AsyncMock()
    mock_repo.get_analytics_by_date.side_effect = Exception("DB fail")

    with patch("src.event_service.user_analytics.analytics_routes.AnalyticsRepository", return_value=mock_repo):
        response = client.get("/v2/analytics?on=2025-10-23")
        assert response.status_code == 500
        assert "DB fail" in response.text

def test_get_analytics_since_exception():
    mock_repo = AsyncMock()
    mock_repo.get_analytics_since_date.side_effect = Exception("Query fail")

    with patch("src.event_service.user_analytics.analytics_routes.AnalyticsRepository", return_value=mock_repo):
        response = client.get("/v2/analytics?since=2025-10-20")
        assert response.status_code == 500
        assert "Query fail" in response.text
def test_get_analytics_today_exception():
    mock_repo = AsyncMock()
    mock_repo.get_todays_stats.side_effect = Exception("Today fail")

    with patch("src.event_service.user_analytics.analytics_routes.AnalyticsRepository", return_value=mock_repo):
        response = client.get("/v2/analytics")
        assert response.status_code == 500
        assert "Today fail" in response.text