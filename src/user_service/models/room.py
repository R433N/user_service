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

    def create_room(self, user_id, session_code, project_name):
        room_id = uuid.uuid4()
        try:
            self.session.execute(
                update(Room)
                .where(Room.user_id == user_id, Room.active != 0)
                .values(active=0)
            )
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

    def get_room_id_by_code(self, study_session_code):
        result = self.session.execute(
            select(Room.id).where(
                Room.session_code == study_session_code and Room.active == 1
            )
        ).scalar_one_or_none()
        return result

    async def get_room_by_room_id(self, room_id):
        stmt = select(Room).where(Room.id == room_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


# return RoomRepository
def get_room_repository(db: Session = Depends(get_db)) -> RoomRepository:
    return RoomRepository(db)
