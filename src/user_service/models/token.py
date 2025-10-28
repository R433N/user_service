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
from fastapi import FastAPI, Depends, Response
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped
from fastapi import Depends
from shared.database import get_db
from pydantic import BaseModel, EmailStr
from user_service.password import Password
import re
from nicegui import ui
import time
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
    counter = Column(Integer, nullable=False, default=0)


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
                    jwt=token.decode("utf-8"),
                    created_date=datetime.now(timezone.utc),
                )
            )
            self.session.commit()
            return Token(jwt=token)
        except Exception as e:
            return e

    async def deactivate_token(self, token: str):
        try:
            stmt = update(Token).where(Token.jwt == token).values(active=0)
            result = self.session.execute(stmt)
            self.session.commit()

            return result
        except Exception as e:
            return e

    async def use_token(self, jwt: str):
        stmt = self.session.execute(
            select(Token).where(Token.jwt == jwt, Token.active == 1)
        )
        stmt.counter -= 1
        self.session.commit()
        if stmt.counter < 0:
            return Response(status_code=429)

    async def rate_limit(self):
        stmt = self.session.execute(
            update(Token).where(Token.active == 1).values(counter=2 * Token.tier)
        )
        self.session.commit()


def get_token_repository(db: Session = Depends(get_db)) -> TokenRepository:
    return TokenRepository(db)
