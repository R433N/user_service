from sqlalchemy import String, select, insert, delete, Column, UUID, Integer, update, Boolean, DateTime
from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped
from fastapi import Depends
from shared.database import get_db
from pydantic import BaseModel, EmailStr
from user_service.password import Password
import re
from nicegui import ui
from user_service.models.enums import SecurityQuestion, QUESTION

import sqlalchemy as sa

import uuid
from datetime import datetime

Base = declarative_base()


# Reference: https://www.youtube.com/watch?v=-PIJtwJwwOE
# This function validates the inserted email form
def is_valid_email(user_email):
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, user_email))


class User(Base):
    """
    User model used by SQLAlchemy to interact with the database. When you look up a user in the database, you will get an instance of this class back. This is the database's view of users.
    """

    __tablename__ = "users"
    # Make sure id has UUID types, so a user does not insert their id, but the system does
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(
        String, unique=True, index=True, primary_key=False
    )  # added unique index for name
    email: Mapped[EmailStr] = mapped_column(String, unique=True, primary_key=False)
    password: Mapped[str] = mapped_column(String, primary_key=False)
    tier = Column(Integer, nullable=False, default=1)
    total_minutes = Column(
        Integer, nullable=False, server_default=sa.text("0"), default=0
    )
    security_question = Column(Integer, nullable=False)
    security_answer = Column(String, nullable=False)


class UserRepository:
    """
    Controls manipulation of the users table.
    """

    def __init__(self, session: Session):
        self.session = session

    # call a user if a client inserts a proper form of email
    async def create(self, name: str, email: str, password: str) -> User:
        try:
            if not is_valid_email(email):
                raise Exception(f"{email} is an invalid email format. Try again")

            user_id = uuid.uuid4()
            tier = 1
            hashed_password = Password.get_password_hash(password)
            self.session.execute(
                insert(User).values(
                    id=user_id,
                    name=name,
                    email=email,
                    password=hashed_password,
                    tier=tier,
                )
            )

            self.session.commit()
            return User(
                id=user_id,
                name=name,
                email=email,
                password=hashed_password,
                tier=tier,
            )

        # except (
        #     IntegrityError
        # ):  # since api will catch this, also import it at top of page
        #     self.session.rollback()
        #     ui.notify(
        #         f"User with name: '{name}' or email: '{email}' already exists. Please try again."
        #     )
        #     raise ValueError("Duplicate username or email.")

        except Exception as e:
            self.session.rollback()
            ui.notify(f"Unexpected error: {e}")
            raise

    async def delete(self, id: uuid) -> None:
        stmt = delete(User).where(User.id == id)
        result = self.session.execute(stmt)
        self.session.commit()
        return result

    async def save_security_qeustion(
        self, id: uuid, question: int, answer: str
    ) -> bool:
        # hashed_answer = Password.get_password_hash(answer)
        stmt = (
            update(User)
            .where(User.id == id)
            .values(security_question=question, security_answer=answer)
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result.rowcount > 0

    async def get_security_question(self, id: uuid) -> SecurityQuestion:
        stmt = select(User.security_question).where(User.id == id)
        result = self.session.execute(stmt).scalar_one_or_none()
        if result is None:
            return {"None"}
        question_number = SecurityQuestion(result)
        return question_number

    async def verify_security_answer(self, id: uuid, answer: str) -> bool:
        stmt = select(User.security_answer).where(
            User.id == id and User.security_answer == answer
        )
        result = self.session.execute(stmt).scalar_one_or_none()
        if not result:
            return False
        return True

    async def get_user_id(self, name: str) -> UUID:
        stmt = select(User).where(User.name == name)
        result = self.session.execute(stmt).scalar_one_or_none()
        self.session.commit()
        return result.id

    async def get_all(self, limit: int | None = None) -> list[User]:
        """Get all users"""
        stmt = select(User)
        # checks for limit, limit is set in admin -> main.py and is 100
        if limit is not None:
            stmt = stmt.limit(limit)
        users = self.session.scalars(stmt).all()
        return users

    async def get_by_name(self, name: str) -> User:
        """Get user by name, edited to use db to have faster lookup to find just the name
        added user index with alembic"""
        user_query = select(User).where(User.name == name)
        result = self.session.execute(user_query).scalar_one_or_none()
        return result

    async def get_by_email(self, email: EmailStr) -> User:
        """Get user by email, edited to use db to have faster lookup to find just the email
        added user index with alembic"""
        user_query = select(User).where(User.email == email)
        result = self.session.execute(user_query).scalar_one_or_none()
        return result

    # As the instruction mentions, the system has to find a user by their id, not their name
    async def get_by_user_id(self, id: str) -> User:
        """Get user by name"""
        try:
            user = next((u for u in await self.get_all() if str(u.id) == id), None)
        except Exception as e:
            {f"Error: {e}"}

        return user

    # This is for the new functionality in Let us Rest for the user endpoints
    # Teacher said to add new fucntionaloty as needed.

    async def update_user(self, user_id: str, updates: dict):
        """Update a user's fields given their ID (stored as string)."""

        # Remove restricted fields
        updates.pop("password", None)
        updates.pop("id", None)

        new_password = updates.pop("new_password", None)
        if new_password:
            # updates["password"] = new_password
            updates["password"] = Password.get_password_hash(new_password)
        # user_id_uuid = uuid.UUID(user_id)
        stmt = (
            update(User)
            .where(User.id == user_id)  # get the user id as a string
            .values(**updates)
        )
        result = self.session.execute(stmt)

        if result.rowcount == 0:
            self.session.rollback()
            return None

        self.session.commit()

        updated_user = self.session.query(User).filter(User.id == str(user_id)).first()
        return updated_user

    async def delete_by_id(self, user_id: str) -> bool:
        """Delete a user by ID (DB-agnostic, works in SQLite and Postgres)."""
        user = await self.get_by_user_id(user_id)
        if not user:
            return False

        self.session.delete(user)
        self.session.commit()
        return True

    async def update_password(self, user_id: str, new_password: str):
        """Update the user's password hash."""
        try:
            uid = uuid.UUID(user_id)
        except (ValueError, TypeError):
            return False

        hashed = Password.get_password_hash(new_password)
        stmt = update(User).where(User.id == uid).values(password=hashed)
        result = self.session.execute(stmt)
        self.session.commit()
        return result.rowcount > 0

    async def update_password_by_email(
        self, email: EmailStr, new_password: str
    ) -> bool:
        # email = str(email)
        hashed = Password.get_password_hash(new_password)
        user_query = select(User).where(User.email == email.value)
        result = self.session.execute(user_query).scalar_one_or_none()
        if not result:
            return False

        stmt = update(User).where(User.email == email).values(password=hashed)
        res = self.session.execute(stmt)
        self.session.commit()
        if res.rowcount > 0:
            return True
        return False

    async def verify_password(self, user, password: str) -> bool:
        """Verify that a plain password matches the stored hashed password."""
        try:
            return Password.verify(password, user.password) or user.password == password
        except Exception:
            return user.password == password

    async def verify_user_by_name_and_password(self, name: str, password: str) -> bool:
        user_query = select(User).where(
            User.name == name and Password.verify_password(password, User.password)
        )
        result = self.session.execute(user_query).scalar_one_or_none()
        if not result:
            return None
        else:
            return result.id

    def increment_minutes(self, user_id: str, minutes: int):
        # this is the fuvntion for increasing minutes that i use in Start timer and End Timter
        # It then gets used in leaderboards
        # this gets an error if I make it async
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(total_minutes=User.total_minutes + minutes)
            .returning(User)
        )
        result = self.session.execute(stmt)
        self.session.commit()
        return result.scalar_one()

    def get_leaderboard(self):
        # creates a leaderboard endpoint, that has it ranked in descdeing mintues
        # use desc
        # wont work if its async
        stmt = select(User).order_by(User.total_minutes.desc())
        result = self.session.execute(stmt)
        return result.scalars().all()

    async def log_in(self, email: EmailStr, password: str):
        user = await self.get_by_email(email)
        if not user:
            return False
        is_password_valid = Password.verify_password(password, user.password)
        if is_password_valid is False:
            return False
        return True
    
def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)

def format_minutes(total_minutes: int) -> str:
    if total_minutes < 60:
        return f"{total_minutes}m"
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if minutes == 0:
        return f"{hours}h"
    return f"{hours}h {minutes}m"

# This class is user input. A user inserts their personal information to database
class UserSchema(BaseModel):
    """
    The application's view of users. This is how the API represents users (as opposed to how the database represents them).
    """

    name: str
    email: EmailStr
    password: str

    @classmethod
    def from_db_model(cls, user: User) -> "UserSchema":
        """Create a UserSchema from a User"""
        return cls(
            name=user.name,
            email=user.email,
            password=user.password,
        )


# This class is for user output. This is the information to check through UI, and it does not reveal users' passsord.
class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    tier: int

    @classmethod
    def from_db_model(cls, user: User) -> "UserOut":
        """Create a UserOut from a User"""
        return cls(
            id=str(user.id),
            name=user.name,
            email=user.email,
            tier=user.tier,
        )

#This class is for study sessions created by users
class StudySession(Base):
    __tablename__ = "study_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    duration = Column(Integer, nullable=False)
    completed = Column(Boolean, nullable=False, default=False)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
