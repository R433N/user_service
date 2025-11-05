from sqlalchemy import String, select, insert, delete, Column, UUID, Integer, update
from sqlalchemy.orm import declarative_base, Session, mapped_column, Mapped
from fastapi import Depends
from shared.database import get_db
from pydantic import BaseModel, EmailStr
from user_service.password import Password
import re
from nicegui import ui
from sqlalchemy import DateTime
from datetime import datetime
from user_service.models.user import Base
from sqlalchemy.exc import IntegrityError
from user_service.models.user import User
import uuid
import time
from datetime import datetime, timezone


# Friendship System
class Friendship(Base):
    __tablename__ = "friendships"
    __table_args__ = {"extend_existing": True}
    # Make sure id has UUID types, so a user does not insert their id
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    requester_id = Column(UUID(as_uuid=True), nullable=False)  # user who sends request
    addressee_id = Column(
        UUID(as_uuid=True), nullable=False
    )  # user who receives request
    status = Column(String, nullable=False, default="pending")  # pending or accepted
    sent_timestamp = Column(
        DateTime, nullable=False, default=datetime.now(timezone.utc)
    )


class FriendRequestCreate(BaseModel):
    to: str  # UUID of the user you want to send a request to


class FriendshipRepository:
    def __init__(self, session: Session):
        self.session = session

    async def send_request(self, requester_id: uuid.UUID, addressee_id: uuid.UUID):
        # Prevent duplicate requests
        existing = self.session.execute(
            select(Friendship).where(
                (
                    (Friendship.requester_id == requester_id)
                    & (Friendship.addressee_id == addressee_id)
                )
                | (
                    (Friendship.requester_id == addressee_id)
                    & (Friendship.addressee_id == requester_id)
                )
            )
        ).scalar_one_or_none()
        # If a friendship or request already exists, raise an error
        if existing:
            raise ValueError("Friend request already exists")
        # Create new friendship request
        friendship = Friendship(
            requester_id=requester_id, addressee_id=addressee_id, status="pending"
        )
        self.session.add(friendship)
        self.session.commit()
        return friendship

    # Accept a friend request
    async def accept_request(self, requester_id: uuid.UUID, addressee_id: uuid.UUID):
        friendship = self.session.execute(
            # Find the pending friendship request
            select(Friendship).where(
                (Friendship.requester_id == requester_id)
                & (Friendship.addressee_id == addressee_id)
            )
        ).scalar_one_or_none()

        if not friendship:
            raise ValueError("Friend request not found")

        friendship.status = "accepted"
        self.session.commit()
        return friendship

    # Assign friendships to a unique user id(reference)
    async def list_friends(self, user_id: uuid.UUID):
        friends = (
            self.session.execute(
                select(Friendship).where(
                    (
                        (Friendship.requester_id == user_id)
                        | (Friendship.addressee_id == user_id)
                    )
                    & (Friendship.status == "accepted")
                )
            )
            .scalars()
            .all()
        )
        return friends

    # Version2 related methods
    # Get pending requests based on direction (incoming or outgoing)
    async def get_pending_requests(self, user_id: uuid.UUID, direction: str):
        if direction == "incoming":
            # Requests where the user is the addressee
            stmt = select(Friendship).where(
                # Addressee is the user and status is pending
                (Friendship.addressee_id == user_id)
                & (Friendship.status == "pending")
            )
        else:
            # Requests where the user is the requester
            stmt = select(Friendship).where(
                # Requester is the user and status is pending
                (Friendship.requester_id == user_id)
                & (Friendship.status == "pending")
            )

        requests = self.session.scalars(stmt).all()
        # Return the required data
        return [
            {
                "id": str(f.id),
                "from": str(f.requester_id),
                "to": str(f.addressee_id),
                "status": f.status,
                "sent_timestamp": f.sent_timestamp.isoformat(),
            }
            for f in requests
        ]

    # Delete a pending friend request
    async def delete_request(self, requester_id: uuid.UUID, addressee_id: uuid.UUID):
        # Find the pending friendship
        friendship = self.session.execute(
            # Conditions to find the pending request
            select(Friendship).where(
                (
                    Friendship.requester_id == requester_id
                )  # Requester matches with input
                & (
                    Friendship.addressee_id == addressee_id
                )  # Addressee matches with input
                & (Friendship.status == "pending")  # Status is pending
            )
        ).scalar_one_or_none()

        # If no such friendship exists, return False
        if not friendship:
            return False
        # Delete the friendship and commit changes
        self.session.delete(friendship)
        self.session.commit()
        return True

    # Get a specific friend relationship by friend_id
    async def get_friend_by_id(self, user_id: uuid.UUID, friend_id: uuid.UUID):
        """Return a specific friend relationship by friend_id."""
        friendship = self.session.execute(
            select(Friendship).where(  # Selecting from Friendship table
                (  # Conditions to find the friendship
                    (
                        (Friendship.requester_id == user_id)
                        & (Friendship.addressee_id == friend_id)
                    )
                    | (
                        (Friendship.addressee_id == user_id)
                        & (Friendship.requester_id == friend_id)
                    )
                )
                & (Friendship.status == "accepted")  # Only accepted friendships
            )
        ).scalar_one_or_none()
        return friendship  # Return the found friendship or none if not found

    # Get a specific friend relationship by friend's name
    async def get_friend_by_name(self, user_id: uuid.UUID, friend_name: str):
        """Return a specific friend by name (requires join with User)."""
        # First, find the friend user by name
        friend_user = self.session.execute(
            select(User).where(User.name == friend_name)
        ).scalar_one_or_none()
        # If no such user exists, return None
        if not friend_user:
            return None

        # Then check if friendship exists
        return await self.get_friend_by_id(user_id, friend_user.id)

    # Delete friendship between user and a friend
    async def delete_friendship(self, user_id: uuid.UUID, friend_id: uuid.UUID):
        """Delete friendship between user and friend (if exists)."""
        # Find the friendship
        friendship = await self.get_friend_by_id(user_id, friend_id)
        if not friendship:
            return False
        # If friendship exists, delete it
        self.session.delete(friendship)
        self.session.commit()
        return True


def get_friendship_repository(db: Session = Depends(get_db)) -> FriendshipRepository:
    return FriendshipRepository(db)
