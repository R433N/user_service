from sqlalchemy import (
    String,
    insert,
    update,
    Column,
    UUID,
    Integer,
    DateTime,
)
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped
from fastapi import Depends
from shared.database import get_db
from pydantic import BaseModel, EmailStr
from user_service.password import Password
import re
from nicegui import ui

from sqlalchemy.exc import IntegrityError

import uuid

Base = declarative_base()


class Token(Base):
    __tablename__ = "token"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    jwt = Column(String, nullable=False, default=None)
    active = Column(Integer, nullable=False, default=1)
    created_date = Column(DateTime, nullable=False)


class TokenRepository:
    def __init__(self, session):
        self.session = session

    async def create(self, user_id: uuid, token: str):
        try:
            self.session.execute(
                update(Token)
                .where(Token.user_id == user_id, Token.active != 0)
                .values(active=0)
            )
            token_id = uuid.uuid4()
            self.session.execute(
                insert(Token).values(
                    id=token_id,
                    user_id=user_id,
                    jwt=token,
                    created_date=datetime.now(timezone.utc),
                )
            )
            self.session.commit()
            return Token(jwt=token)
        except Exception as e:
            return e


def get_token_repository(db: Session = Depends(get_db)) -> TokenRepository:
    return TokenRepository(db)
