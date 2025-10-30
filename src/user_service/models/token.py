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

import threading
from fastapi import FastAPI, Depends, Response
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped
from fastapi import Depends
from shared.database import get_db
from pydantic import BaseModel, EmailStr
from user_service.password import Password
from user_service.models.user import User
import re
from nicegui import ui
import time
from sqlalchemy.exc import IntegrityError

import uuid

Base = declarative_base()


# def refresh_token_count():
#     while True:
#         print("hello world")
#         time.sleep(10)


# def start_token_refresher():
#     t = threading.Thread(target=refresh_token_count, daemon=True)
#     t.start()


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

        token_query = select(Token).where(Token.jwt == jwt, Token.active == 1)
        token_result = self.session.execute(token_query).scalar_one_or_none()
        now = datetime.now(timezone.utc)

        user_stmt = (
            select(User)
            .join(Token, Token.user_id == User.id)
            .where(Token.jwt == jwt, Token.active == 1)
        )
        user_result = self.session.execute(user_stmt).scalar_one_or_none()
        self.session.commit()
        is_token_valid = rate_limit(token_result.id, user_result.tier)

        if is_token_valid == False:
            return Response(status_code=429)

        stmt = (
            update(Token)
            .where(Token.jwt == jwt, Token.active == 1, Token.counter > 0)
            .values(counter=token_result.counter - 1)
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result

    async def rate_limit(self):
        self.session.execute(
            update(Token).where(Token.active == 1).values(counter=2 * Token.tier)
        )
        self.session.commit()


store = {}


def rate_limit(key, tier) -> bool:
    now = int(time.time())
    # now is start and 0 is count
    window = store.get(key, (now, 0))
    # This is because store contains two variables
    start, count = window
    if now - start >= 100:
        start, count = now, 0

    limit = 2 * max(1, tier or 0) if tier else 1
    count += 1
    # store contains two variables start and count
    store[key] = (start, count)

    if count > limit:
        return False
    return True


def get_token_repository(db: Session = Depends(get_db)) -> TokenRepository:
    return TokenRepository(db)
