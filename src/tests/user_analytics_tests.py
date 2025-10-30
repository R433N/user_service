#we will be testing the analytics_session_tracker router
import pytest
import datetime
from src.event_service.user_analytics.analytics_repository import AnalyticsRepository

repo = AnalyticsRepository()

def test_todays_stats():
    today = str(datetime.date.today())

    #fake session and user data
    repo.daily_sessions[today] = [10, 20, 30, 40]
    repo.daily_active_users[today] = [5, 15, 25, 35]

    result = repo.get_todays_stats()
    assert result.session_min == 10
    assert result.session_max == 40
    assert result.session_mean == 25
    assert result.session_median == 25
    assert result.session_top95 == 40
    assert result.max_users_tdy == 35

def test_analytics_by_date():
    date_str = "2025-10-23"
    result = pytest.run(repo.get_analytics_by_date(date_str))
    assert result.session_min == 10
    assert result.session_max == 40
    assert result.session_mean == 25
    assert result.session_median == 25
    assert result.session_top95 == 40
    assert result.max_users_tdy == 35

def test_analytics_since_date():
    date_str = "2025-10-23"
    result = pytest.run(repo.get_analytics_since_date(date_str))
    assert result.session_min == 5
    assert result.session_max == 40
    assert result.session_mean == 22.5
    assert result.session_median == 22.5
    assert result.session_top95 == 40
    assert result.max_users_tdy == 40

def test_no_data():
    #test when there is no data for the date
    date_str = "2023-01-01"
    result = pytest.run(repo.get_analytics_by_date(date_str))
    assert result.session_min == 0
    assert result.session_max == 0
    assert result.session_mean == 0
    assert result.session_median == 0
    assert result.session_top95 == 0
    assert result.max_users_tdy == 0

def test_no_data_since_date():
    #test when there is no data since the date
    date_str = "2023-01-01"
    result = pytest.run(repo.get_analytics_since_date(date_str))
    assert result.session_min == 0
    assert result.session_max == 0
    assert result.session_mean == 0
    assert result.session_median == 0
    assert result.session_top95 == 0
    assert result.max_users_tdy == 0












    