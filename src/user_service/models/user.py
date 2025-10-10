from pydantic import BaseModel
from sqlalchemy import select, insert, delete, String
from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped
from fastapi import Depends
from shared.database import get_db
from pwdlib import PasswordHash

Base = declarative_base()


# 이게 교수가 준 password security webiste관련된거

password_hash = PasswordHash.recommended()


def get_password_hash(password):
    return password_hash.hash(password)


def verify_password(plain_password, hashed_password):
    return password_hash.verify(plain_password, hashed_password)


class User(Base):
    """
    User model used by SQLAlchemy to interact with the database. When you look up a user in the database, you will get an instance of this class back. This is the database's view of users.
    """

    __tablename__ = "users"
    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, primary_key=False)
    email: Mapped[str] = mapped_column(String, unique=False, primary_key=False)
    password: Mapped[str] = mapped_column(String, primary_key=False)


class UserRepository:
    """
    Controls manipulation of the users table.
    """

    def __init__(self, session: Session):
        self.session = session

    async def create(self, user_id: str, name: str, email: str, password: str) -> User:
        hashed_password = get_password_hash(password)
        self.session.execute(
            insert(User).values(
                user_id=user_id, name=name, email=email, password=hashed_password
            )
        )

        # result = self.session.execute(insert(User), [{"name": name}])
        self.session.commit()
        return User(user_id=user_id, name=name, email=email, password=hashed_password)

    async def delete(self, name: str) -> None:
        user = await self.get_by_name(name)
        stmt = delete(User).where(User.name == name)
        result = self.session.execute(stmt)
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


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


class UserSchema(BaseModel):
    """
    The application's view of users. This is how the API represents users (as opposed to how the database represents them).
    """

    user_id: str
    name: str
    email: str
    password: str

    @classmethod
    def from_db_model(cls, user: User) -> "UserSchema":
        """Create a UserSchema from a User"""
        return cls(
            user_id=user.user_id,
            name=user.name,
            email=user.email,
            password=user.password,
        )
