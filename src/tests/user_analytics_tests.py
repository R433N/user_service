#we will be testing the analytics_session_tracker router
import datetime
from event_service.user_analytics.analytics_repository import AnalyticsRepository
from event_service.user_analytics import analytics_session_tracker


analytics_session_tracker.get_redis_client = lambda: FakeRedis()


repo = AnalyticsRepository()

class FakeRedis:
    def __init__(self):
        self.store = {}
        self.sets = {}

    def setex(self, key, ttl, value):
        self.store[key] = value

    def sadd(self, name, value):
        self.sets.setdefault(name, set()).add(value)

    def sismember(self, name, value):
        return value in self.sets.get(name, set())

    def smembers(self, name):
        return self.sets.get(name, set())

    def exists(self, key):
        return key in self.store

    def srem(self, name, value):
        if name in self.sets:
            self.sets[name].discard(value)

    def scard(self, name):
        return len(self.sets.get(name, set()))


def test_todays_stats():
    repo = AnalyticsRepository()
    today = str(datetime.date.today())

    #fake session and user data
    repo.daily_sessions[today] = [10, 20, 30, 40]
    repo.daily_active_users[today] = [5, 15, 25, 35]

    result = repo.get_todays_stats()
    assert result.session_length["min"] == 10
    assert result.session_length["max"] == 40
    assert result.session_length["mean"] == 25
    assert result.session_length["median"] == 25
    assert result.session_length["p95"] == 30
    assert result.active_users["max"] == 35

def test_analytics_by_date():
    repo = AnalyticsRepository()
    date_str = "2025-10-23"
    result = repo.get_analytics_by_date(date_str)
    assert result.session_length["min"] == 10
    assert result.session_length["max"] == 40
    assert result.session_length["mean"] == 25
    assert result.session_length["median"] == 25
    assert result.session_length["p95"] == 30
    assert result.active_users["max"] == 35

def test_analytics_since_date():
    repo = AnalyticsRepository()
    date_str = "2025-10-23"
    result = repo.get_analytics_since_date(date_str)
    assert result.session_length["min"] == 5
    assert result.session_length["max"] == 40
    print(result.session_length)
    assert round(result.session_length["mean"],1) == 22.5
    assert round(result.session_length["median"], 1) == 22.5
    assert result.session_length["p95"] == 35
    assert result.active_users["max"] == 40

def test_no_data():
    #test when there is no data for the date
    repo = AnalyticsRepository()
    date_str = "2023-01-01"
    result = repo.get_analytics_by_date(date_str)
    assert result.session_length["min"] == 0
    assert result.session_length["max"] == 0
    assert result.session_length["mean"] == 0
    assert result.session_length["median"] == 0
    assert result.session_length["p95"] == 0
    assert result.active_users["max"] == 0

def test_no_data_since_date():
    repo = AnalyticsRepository()
    #test when there is no data since the date
    date_str = "2026-01-01"
    result = repo.get_analytics_since_date(date_str)
    assert result.session_length["min"] == 0
    assert result.session_length["max"] == 0
    assert result.session_length["mean"] == 0
    assert result.session_length["median"] == 0
    assert result.session_length["p95"] == 0
    assert result.active_users["max"] == 0

def test_daily_max_updated(fake_redis):
    #test that the daily max active users is updated correctly
    repo = AnalyticsRepository()
    today = datetime.date.today().isoformat()
    fake_redis.sadd(f"active_users:{today}", "user1")
    fake_redis.sadd(f"active_users:{today}", "user2")
    fake_redis.sadd(f"active_users:{today}", "user3")

    active_count = len(fake_redis.smembers(f"active_users:{today}"))
    repo.daily_active_users[today] = [active_count]

    result = repo.get_todays_stats()
    assert result.active_users["max"] == 3
