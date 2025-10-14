<<<<<<< HEAD
from pydantic import BaseModel 
from sqlalchemy import select, delete, String
=======
from sqlalchemy import String, select, insert, delete, Column, UUID
>>>>>>> main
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
    name: Mapped[str] = mapped_column(String, unique=True, primary_key=False)
    email: Mapped[EmailStr] = mapped_column(String, unique=True, primary_key=False)
    password: Mapped[str] = mapped_column(String, primary_key=False)


class UserRepository:
    """
    Controls manipulation of the users table.
    """

    def __init__(self, session: Session):
        self.session = session

<<<<<<< HEAD
    async def create(self, name: str) -> User:
        result = self.session.execute(insert(User), [{"name": name}])
        await self.session.execute(result)
        await self.session.commit()
        return User(name=name)
=======
    # call a user if a client inserts a proper form of email
    async def create(self, name: str, email: str, password: str) -> User:
        try:
            if not is_valid_email(email):
                raise Exception(f"{email} is an invalid email format. Try again")
>>>>>>> main

            user_id = uuid.uuid4()
            hashed_password = Password.get_password_hash(password)
            self.session.execute(
                insert(User).values(
                    id=user_id, name=name, email=email, password=hashed_password
                )
            )

            # result = self.session.execute(insert(User), [{"name": name}, {}])
            self.session.commit()
            return User(id=user_id, name=name, email=email, password=hashed_password)
        
        
        except IntegrityError: # since api will catch this, also import it at top of page
            self.session.rollback() 
            ui.notify(f"User '{name}' already exists. Please choose another name to add.")
            raise ValueError("Duplicate username or email.")
        
        except Exception as e:
            self.session.rollback()
            ui.notify(f"Unexpected error: {e}")
            raise

    async def delete(self, id: uuid) -> None:
        # user = await self.get_by_name(user_id)
        stmt = delete(User).where(User.id == id)
        result = self.session.execute(stmt)
        self.session.delete(user)
        self.session.commit()
        return result

    async def get_all(self) -> list[User]:
        """Get all users"""
        users = self.session.scalars(select(User)).all()
        return users

    async def get_by_name(self, name: str) -> User:
        """Get user by name"""
        user = next((u for u in await self.get_all() if u.name == name), None)
        return user

    # As the instruction mentions, the system has to find a user by their id, not their name
    async def get_by_user_id(self, id: uuid) -> User:
        """Get user by name"""
        user = next((u for u in await self.get_all() if str(u.id) == id), None)
        return user


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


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

    @classmethod
    def from_db_model(cls, user: User) -> "UserOut":
        """Create a UserOut from a User"""
        return cls(
            id=str(user.id),
            name=user.name,
            email=user.email,
        )
