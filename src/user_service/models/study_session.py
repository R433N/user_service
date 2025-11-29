import uuid
from shared.database import get_db
from fastapi import Depends
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from user_service.models.user import Base
from user_service.models.room import Room
from sqlalchemy import (
    func,
    insert,
    select,
    update,
    Column,
    UUID,
    Integer,
    DateTime,
)


# This class is for study sessions created by users
class StudySession(Base):
    __tablename__ = "study_sessions"
    __table_args__ = {"extend_existing": True}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    room_id = Column(UUID(as_uuid=True), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(Integer, nullable=False)
    created_time = Column(DateTime, nullable=False)


base_time = 30


class StudySessionRepository:
    def __init__(self, session):
        self.session = session

    # Create a new study session for the user and room
    def create(
        self,
        study_session_user_id,
        study_session_room_id,
    ):
        try:
            self.session.execute(
                update(StudySession)
                .where(
                    StudySession.user_id == study_session_user_id,
                    StudySession.status == 0,
                )
                .values(status=4)
            )
            study_session_id = uuid.uuid4()
            # A new StudySession row with status 0 is inserted as a default
            stmt = insert(StudySession).values(
                id=study_session_id,
                user_id=study_session_user_id,
                room_id=study_session_room_id,
                start_time=None,
                end_time=None,
                status=0,
                created_time=datetime.now(timezone.utc),
            )
            result = self.session.execute(stmt)
            self.session.commit()
            return result
        except Exception as e:
            print(e)

    # Return the number of completed sessions, status == 2 for a user
    def count_completed_sessions(self, user_id):
        try:
            stmt = (
                select(func.count())
                .select_from(StudySession)
                .where(
                    StudySession.user_id == user_id,
                    StudySession.status == 2,
                )
            )
            result = self.session.execute(stmt).scalar_one()
            return result
        except Exception as e:
            print(e)
            return 0

    def get_next_session_duration(self, user_id):
        completed_session_num = self.count_completed_sessions(user_id)
        stmt = (
            select(func.count())
            .select_from(StudySession)
            .where(
                StudySession.user_id == user_id,
            )
        )
        totoal_session_num = self.session.execute(stmt).scalar_one()

        # If no completed sessions, just return the base time, which is 30min
        if completed_session_num <= 0:
            return base_time

        if not completed_session_num or completed_session_num <= 0:
            return base_time

        ratio = completed_session_num / totoal_session_num
        scale = 0.5 + ratio
        minutes = int(base_time * scale)
        return minutes

    # Mark an in progress(status == 1) session for this user's status to completed(status == 2)
    def complete_session(self, user_id, room_id):
        stmt = (
            update(StudySession)
            .where(
                StudySession.user_id == user_id,
                StudySession.room_id == room_id,
                StudySession.status == 1,
            )
            .values(
                status=2,
                end_time=datetime.now(timezone.utc),
            )
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result

    # Update the status of a not started session to a received status.
    def update_status(self, user_id, room_id, status):
        stmt = (
            update(StudySession)
            .where(
                StudySession.status == 0,
                StudySession.user_id == uuid.UUID(user_id),
                StudySession.room_id == room_id,
            )
            .values(status=status, start_time=datetime.now(timezone.utc))
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result

    # Return all study sessions of the user
    async def list_sessions_by_user(self, user_id):
        stmt = select(StudySession).where(StudySession.user_id == uuid.UUID(user_id))
        result = self.session.execute(stmt)
        return result.scalars().all()

    # Return all study sessions and rooms of the user
    async def list_with_room_by_user(self, user_id):
        stmt = (
            select(StudySession, Room)
            .join(Room, StudySession.room_id == Room.id)
            .where(StudySession.user_id == uuid.UUID(user_id))
        )
        result = self.session.execute(stmt)
        return result.all()


def get_study_session_repository(
    db: Session = Depends(get_db),
) -> StudySessionRepository:
    return StudySessionRepository(db)
