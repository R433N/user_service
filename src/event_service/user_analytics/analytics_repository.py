import datetime
from statistics import mean, median
from src.event_service.user_analytics.analytics_model import AnalyticsModel
from src.event_service.user_analytics.analytics_session_tracker import get_active_users_count


class AnalyticsRepository:
    def __init__(self):
        self.daily_sessions = {
            "2025-10-23": [10, 20, 30, 40],  # example data
            "2025-10-24": [5, 15, 25, 35],
        }
        self.daily_active_users = {
            "2025-10-23": [5, 15, 25, 35],
            "2025-10-24": [10, 20, 30, 40],
        }

    # ---------------- Helper ----------------
    def compute_stats(self, sessions, active_users_today):
        #compute the values for the analytics model class constructor
        if not sessions:
            return AnalyticsModel(0, 0, 0, 0, 0, 0, 0)

        sessions.sort()
        p95_index = max(0, int(0.95 * len(sessions)) - 1)
        currently_active = get_active_users_count()

        return AnalyticsModel(
            session_min=min(sessions),
            session_max=max(sessions),
            session_mean=mean(sessions),
            session_median=median(sessions),
            session_top95=sessions[p95_index],
            curr_act=currently_active,
            max_users_tdy=max(active_users_today) if active_users_today else 0,
        )

    def get_todays_stats(self):
        today = datetime.date.today().isoformat()
        sessions = self.daily_sessions.get(today, [])
        active_users_today = self.daily_active_users.get(today, [])
        return self.compute_stats(sessions, active_users_today)

    async def get_analytics_by_date(self, date_str: str):
        sessions = self.daily_sessions.get(date_str, [])
        active_users = self.daily_active_users.get(date_str, [])
        return self.compute_stats(sessions, active_users)

    async def get_analytics_since_date(self, date_str: str):
        start = datetime.date.fromisoformat(date_str)
        today = datetime.date.today()

        all_sessions = []
        all_active_users = []

        for n in range((today - start).days + 1):
            date_key = (start + datetime.timedelta(days=n)).isoformat()
            all_sessions.extend(self.daily_sessions.get(date_key, []))
            all_active_users.extend(self.daily_active_users.get(date_key, []))

        return self.compute_stats(all_sessions, all_active_users)

    