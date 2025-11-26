from sqlalchemy import Column, Integer, DateTime, ForeignKey, Index, UUID
from sqlalchemy.orm import declarative_base
from user_service.models.user import Base
from datetime import datetime
import uuid

class WeeklyStats(Base):
    """Track user study statistics per week"""
    __tablename__ = "weekly_stats"

    id = Column(UUID(as_uuid = True), primary_key=True, default=uuid.uuid4)
    
    user_id = Column(UUID(as_uuid = True), ForeignKey("users.id", ondelete="CASCADE"), 
    nullable = False, index = True)

    week_start = Column(DateTime, nullable = False)
    week_end = Column(DateTime, nullable = False)

    total_minutes = Column(Integer, nullable = False, default = 0)
    completed_sessions = Column(Integer, nullable = False, default = 0)
    total_sessions = Column(Integer, nullable = False, default = 0)

    rank = Column(Integer, nullable = True)

    created_at = Column(DateTime, default = datetime.utcnow)
    updated_at = Column(DateTime, default = datetime.utcnow, onupdate = datetime.utcnow)

    __table_args__ = (
        Index("idx_user_week", "user_id", "week_start", unique = True),
    )

