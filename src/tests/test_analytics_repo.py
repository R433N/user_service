from src.event_service.user_analytics.analytics_repository import AnalyticsRepository
def test_compute_stats_empty():
    repo = AnalyticsRepository()
    stats = repo.compute_stats([], [])
    
    assert stats.session_length["min"] == 0
    assert stats.session_length["max"] == 0
    assert stats.session_length["mean"] == 0
    assert stats.session_length["median"] == 0
    assert stats.session_length["p95"] == 0
    assert stats.active_users["current"] == 0
    assert stats.active_users["max"] == 0

def test_get_analytics_by_date():
    repo = AnalyticsRepository()
    stats = repo.get_analytics_by_date("2025-10-23")
    
    assert stats.session_length["min"] == 10
    assert stats.session_length["max"] == 40

def test_get_analytics_since_date():
    repo = AnalyticsRepository()
    stats = repo.get_analytics_since_date("2025-10-23")
    
    # sessions from 2025-10-23 and 2025-10-24
    assert stats.session_length["min"] == 5
    assert stats.session_length["max"] == 40

def test_get_todays_stats():
    repo = AnalyticsRepository()
    # This test will use whatever "today" is in the dictionary or empty if not present
    stats = repo.get_todays_stats()
    
    # We just check that it returns an AnalyticsModel
    assert hasattr(stats, "session_length")
    assert hasattr(stats, "active_users")
