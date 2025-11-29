from sqlalchemy import (
    String,
    insert,
    update,
    select,
    Column,
    UUID,
    Integer,
    DateTime,
)
from user_service.models.user import Base

from fastapi import Depends
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from shared.database import get_db
import uuid


class Room(Base):
    __tablename__ = "room"
    __table_args__ = {"extend_existing": True}
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column("user_id", (UUID(as_uuid=True)), nullable=False)
    session_code = Column("session_code", Integer, nullable=False)
    project_name = Column("project_name", String, nullable=True)
    active = Column("active", Integer, nullable=False)
    start_time = Column("start_time", DateTime, nullable=False)
    created_date = Column("created_time", DateTime, nullable=False)


class RoomRepository:
    def __init__(self, session):
        self.session = session

    # Create a new active room for the user.
    def create_room(self, user_id, session_code, project_name):
        room_id = uuid.uuid4()
        try:
            # Deactivates any active rooms for this user
            self.session.execute(
                update(Room)
                .where(Room.user_id == user_id, Room.active != 0)
                .values(active=0)
            )
            # Inserts a new Room row with a id, the session code, and project name
            stmt = insert(Room).values(
                id=room_id,
                user_id=user_id,
                session_code=session_code,
                project_name=project_name,
                active=1,
                start_time=None,
                created_date=datetime.now(timezone.utc),
            )
            self.session.execute(stmt)
            self.session.commit()
            return room_id
        except Exception as e:
            print(e)

    # Set the start time for a user
    def update_start_time(self, user_id, room_id, status):
        stmt = (
            update(Room)
            .where(
                Room.active == 1,
                Room.user_id == uuid.UUID(user_id),
                Room.id == room_id,
            )
            .values(start_time=datetime.now(timezone.utc))
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result

    # Return the id of the active room that matches to the recevied session code
    def get_room_id_by_code(self, study_session_code):
        result = self.session.execute(
            select(Room.id).where(
                Room.session_code == study_session_code and Room.active == 1
            )
        ).scalar_one_or_none()
        return result


# return RoomRepository
def get_room_repository(db: Session = Depends(get_db)) -> RoomRepository:
    return RoomRepository(db)
