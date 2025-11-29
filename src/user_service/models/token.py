from sqlalchemy import (
    String,
    insert,
    update,
    select,
    delete,
    Column,
    UUID,
    Integer,
    DateTime,
)
from authlib.jose import jwt
import os
from user_service.models.user import Base
from dotenv import load_dotenv
from fastapi import Depends, Response
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from shared.database import get_db
from user_service.models.user import User
import time

import uuid


class Token(Base):
    __tablename__ = "token"
    __table_args__ = {"extend_existing": True}
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    jwt = Column(String, nullable=False, default=None)
    active = Column(Integer, nullable=False, default=1)
    created_date = Column(DateTime, nullable=False)


class TokenRepository:
    def __init__(self, session):
        self.session = session

    def get_private_key(self):
        # private_key = None
        # key_path = "src/user_service/private_key.pem"

        # if not os.path.exists(key_path):
        #     sample_key = b"-----BEGIN PRIVATE KEY-----\nMIIBVwIBADANBgkqhkiG9w0BAQEFAASCAT8wggE7AgEAAkEAu...test-key...\n-----END PRIVATE KEY-----\n"
        #     os.makedirs(os.path.dirname(key_path), exist_ok=True)
        #     with open(key_path, "wb") as f:
        #         f.write(sample_key)
        # with open(key_path, "rb") as f:
        #     private_key = f.read()
        # return private_key
        load_dotenv()

        key = os.getenv("private_key")
        if not key:
            raise RuntimeError("PRIVATE_KEY environment variable is not set")

        key = key.replace("\\n", "\n")

        return key.encode("utf-8")

    # Create a new token and deactivate all previous active tokens
    async def create(self, user_id: uuid, token: str):
        try:
            # Deactivate tokens if they are active
            self.session.execute(
                update(Token)
                .where(Token.user_id == user_id, Token.active != 0)
                .values(active=0)
            )
            token_id = uuid.uuid4()
            # Insert a new token
            jwt_value = (
                token.decode("utf-8")
                if isinstance(token, (bytes, bytearray))
                else token
            )
            self.session.execute(
                insert(Token).values(
                    id=token_id,
                    user_id=user_id,
                    jwt=jwt_value,
                    created_date=datetime.now(timezone.utc),
                )
            )
            self.session.commit()
            return Token(jwt=token)
        except Exception as e:
            return e

    async def delete(self, id: uuid) -> None:
        stmt = delete(Token).where(Token.user_id == id)
        result = self.session.execute(stmt)
        self.session.commit()
        return result

    # Deactivate a specific token and set active to 0
    def deactivate_token(self, token: str):
        try:
            stmt = update(Token).where(Token.jwt == token).values(active=0)
            result = self.session.execute(stmt)
            self.session.commit()

            return result
        except Exception as e:
            return e

    # Apply rate-limiting based on user tier if the user is validated
    def use_token(self, token: str, ip_address: str, authenticated_required: bool):
        try:
            token_query = select(Token).where(Token.jwt == token, Token.active == 1)
            token_result = self.session.execute(token_query).scalar_one_or_none()
            if token_result is None:
                # If no active token is found, then use the user's IP address
                if authenticated_required is True:
                    return Response(status_code=401)
                is_token_valid = rate_limit(ip_address, 0)
                if not is_token_valid:
                    return Response(status_code=429)
                else:
                    return None
            else:
                # If there is an active token, link to the user
                private_key = self.get_private_key()

                claims = jwt.decode(token, private_key)
                if claims.validate() is None:
                    user_stmt = (
                        select(User)
                        .join(Token, Token.user_id == User.id)
                        .where(Token.jwt == token, Token.active == 1)
                    )
                    user_result = self.session.execute(user_stmt).scalar_one_or_none()
                    token_id_value = token_result.id
                    user_tier_value = user_result.tier
                    self.session.commit()
                    is_token_valid = rate_limit(token_id_value, user_tier_value)

                    if not is_token_valid:
                        return Response(status_code=429)
                else:
                    return Response(status_code=429)
        except Exception:
            return Response(status_code=401)
        # returning None means succeeded
        return None

    async def get_token_by_user_id(self, user_id: str):
        user_stmt = select(Token.jwt).where(Token.user_id == user_id, Token.active != 0)
        result = self.session.execute(user_stmt).scalar_one_or_none()
        self.session.commit()
        return result


# Storage for time duration
store = {}


# According to the website the Professor provided, limit amount of authentication requests per 10 second
def rate_limit(key, tier) -> bool:
    now = int(time.time())
    # now is start and 0 is count
    window = store.get(key, (now, 0))
    # This is because store contains two variables
    start, count = window
    if now - start >= 10:
        start, count = now, 0

    limit = 4 * max(1, tier or 0) if tier else 1
    count += 1
    # store contains two variables start and count
    store[key] = (start, count)

    if count > limit:
        return False
    return True


# return TokenRepository
def get_token_repository(db: Session = Depends(get_db)) -> TokenRepository:
    return TokenRepository(db)
