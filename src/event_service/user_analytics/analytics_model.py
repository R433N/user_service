class AnalyticsModel:
    def __init__(self, session_min, session_max, session_mean, session_median, session_p95, active_current, active_max):
        self.session_length = {
            "min": session_min,
            "max": session_max,
            "mean": session_mean,
            "median": session_median,
            "p95": session_p95,
        }
        self.active_users = {
            "current": active_current,
            "max": active_max,
        }
