from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from fastapi import Depends
from src.shared.database import get_db
from src.event_service.weekly_stats_model import WeeklyStats
import uuid

class WeeklyStatsRepository:

    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def get_week_bounds(date = None):
        """Get Monday 00:00:00 and Sunday 23:59:59 for a given date's week"""

        if date is None:
            date = datetime.utcnow()

        #Get Monday (weekday: 0=Monday, 6=Sunday)
        days_since_monday = date.weekday()

        week_start = (date - timedelta(days=days_since_monday)).replace(
            hour = 0, minute = 0, second = 0 , microsecond =0)

        week_end = (week_start + timedelta(days=6)).replace(
            hour = 23, minute = 59, second = 59, microsecond = 999999
        )

        return week_start, week_end

    def get_or_create_currentweek(self, user_id: uuid.UUID) -> WeeklyStats:
        """Get current week's stats or create if doesn't exist"""

        week_start, week_end = self.get_week_bounds()

        weekly = (
            self.session.query(WeeklyStats)
            .filter(
                WeeklyStats.user_id == user_id,
                WeeklyStats.week_start == week_start
            )
            .first()
        )

        if weekly:
            return weekly
        # Create new record for current week
        weekly= WeeklyStats(
            user_id=user_id,
            week_start=week_start,
            week_end=week_end,
            total_minutes=0,
            completed_sessions=0,
            total_sessions=0
        )

        self.session.add(weekly)
        self.session.commit()
        self.session.refresh(weekly)

        return weekly

    def add_minutes_to_week(self, user_id: uuid.UUID, minutes: int):
        """Add study minutes to current week"""
        current_week = self.get_or_create_currentweek(user_id)
        current_week.total_minutes += minutes  
        current_week.updated_at = datetime.utcnow()
        self.session.commit()

    def increment_session_count(self, user_id: uuid.UUID, completed: bool = False):
        """Increment total sessions and optionally completed sessions"""
        current_week = self.get_or_create_currentweek(user_id)
        current_week.total_sessions += 1
        if completed:
            current_week.completed_sessions +=1
        current_week.updated_at = datetime.utcnow()
        self.session.commit()

    def mark_session_completed(self, user_id: uuid.UUID, completed: bool = False):
        """Mark current week's session as completed """
        current_week = self.get_or_create_currentweek(user_id)
        if completed:
            current_week.completed_sessions += 1
        current_week.updated_at = datetime.utcnow()
        self.session.commit()    

    def get_previous_week(self, user_id: uuid.UUID):
        """Get previous week's stats"""  
        week_start, _ = self.get_week_bounds()
        prev_week_start = week_start - timedelta(days=7)

        return self.session.query(WeeklyStats).filter(
            WeeklyStats.user_id == user_id,
            WeeklyStats.week_start == prev_week_start
        ).first() 

    def get_user_history(self, user_id: uuid.UUID, limit: int = 10):
        """Get user's weekly stats history"""
        return self.session.query(WeeklyStats).filter(
            WeeklyStats.user_id == user_id
        ).order_by(WeeklyStats.week_start.desc()).limit(limit).all()

    def update_rank(self, user_id: uuid.UUID, rank: int):
        """Update current week's rank"""
        current_week = self.get_or_create_currentweek(user_id)
        current_week.rank = rank
        self.session.commit()

def get_weekly_stats_repository(db: Session = Depends(get_db)) -> WeeklyStatsRepository:
    """Dependency for getting weekly stats repository"""
    return WeeklyStatsRepository(db)








