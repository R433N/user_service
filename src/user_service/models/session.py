# from typing import List, Optional
# from datetime import datetime
# import uuid
# from shared.database import get_db
# from user_service.models.user import Base
# from sqlalchemy import (
#     String,
#     insert,
#     update,
#     select,
#     delete,
#     Column,
#     UUID,
#     Integer,
#     DateTime,
# )


# # This class is for study sessions created by users
# class StudySession(Base):
#     __tablename__ = "study_sessions"
#     __table_args__ = {"extend_existing": True}

#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
#     user_id = Column(UUID(as_uuid=True), nullable=False)
#     start_time = Column(DateTime, nullable=False)
#     end_time = Column(DateTime, nullable=False)
#     created_time = Column(Integer, nullable=False)
#     project_name = Column(String, nullable=False)
#     session_code = Column(String, nullable=False)
#     master = Column(Integer, nullable=False)


# class SessionSchema:
#     def __init__(
#         self,
#         id: uuid.UUID,
#         user_id: uuid.UUID,
#         planned_duration: int,
#         actual_duration: Optional[int],
#         status: str,
#         created_at: datetime,
#     ):
#         self.id = id
#         self.user_id = user_id
#         self.planned_duration = planned_duration
#         self.actual_duration = actual_duration
#         self.status = status
#         self.created_at = created_at


# class SessionRepository:
#     async def create(
#         self,
#         user_id: uuid.UUID,
#         planned_duration: int,
#         actual_duration: Optional[int],
#         status: str,
#     ) -> SessionSchema:
#         conn = await get_db()
#         session_id = uuid.uuid4()
#         await conn.execute(
#             "INSERT INTO sessions (id, user_id, planned_duration, actual_duration, status) VALUES ($1, $2, $3, $4, $5)",
#             session_id,
#             user_id,
#             planned_duration,
#             actual_duration,
#             status,
#         )
#         return await self.get_by_id(session_id)

#     async def get_by_id(self, session_id: uuid.UUID) -> Optional[SessionSchema]:
#         conn = await get_db()
#         row = await conn.fetchrow("SELECT * FROM sessions WHERE id = $1", session_id)
#         if row:
#             return SessionSchema(**row)
#         return None

#     async def get_user_sessions(
#         self, user_id: uuid.UUID, limit: int = 100
#     ) -> List[SessionSchema]:
#         conn = await get_db()
#         rows = await conn.fetch(
#             "SELECT * FROM sessions WHERE user_id = $1 ORDER BY created_at DESC LIMIT $2",
#             user_id,
#             limit,
#         )
#         return [SessionSchema(**row) for row in rows]

#     async def get_completion_stats(self, user_id: uuid.UUID) -> dict:
#         conn = await get_db()
#         row = await conn.fetchrow(
#             """
#             SELECT
#                 COUNT(*) as total_sessions,
#                 COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed_sessions
#             FROM sessions
#             WHERE user_id = $1
#         """,
#             user_id,
#         )

#         return {
#             "total_sessions": row["total_sessions"],
#             "completed_sessions": row["completed_sessions"],
#         }


# def get_session_repository() -> SessionRepository:
#     return SessionRepository()
