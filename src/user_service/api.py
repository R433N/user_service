import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, Response, Request, Query
import logging
from admin.main import ui
from .models.user import (
    UserOut,
    UserRepository,
    UserSchema,
    get_user_repository,
)
from .models.avatar import get_avatar_repository, AVATAR_DIR, AvatarRespository
from .models.token import get_token_repository, TokenRepository
from fastapi import UploadFile, File
from fastapi.responses import FileResponse
from src.event_service.event_routes import router as events_router
from src.event_service.weekly_stats_repository import (
    WeeklyStatsRepository,
    get_weekly_stats_repository,
)
from src.event_service.weekly_reports_routes import router as weekly_report_router

from .models.friendships import (
    get_friendship_repository,
    FriendshipRepository,
    FriendRequestCreate,
)
from src.event_service.user_analytics.analytics_routes import router as analytics_router
import uuid
from authlib.jose import jwt
from zoneinfo import ZoneInfo
from pydantic import BaseModel

from .models.study_session import (
    StudySession,
)
from uuid import UUID

# from sqlalchemy.future import select
from sqlalchemy.orm import Session
from sqlalchemy import select
from shared.database import get_db


logger = logging.getLogger("uvicorn.error")
app = FastAPI(docs_url=None, redoc_url=None)
rate_limit = 10
private_key = None


class AuthenticationInput(BaseModel):
    name: str
    password: str
    expiry: str


class UpdateInput(BaseModel):
    name: str
    email: str
    tier: int
    password: str
    new_password: str


class RequestAccept(BaseModel):
    action: str


class TokenInput(BaseModel):
    jwt: str


# --------------------------------------
#           Original endpoints


@app.post("/users/", status_code=201)
async def create_user(
    user: UserSchema,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
):
    try:
        new_user = await user_repo.create(user.name, user.email, user.password)
        return {"user": UserOut.from_db_model(new_user)}
    except Exception:
        response.status_code = 409
        return {"detail": "Item already exists"}


@app.get("/users/")
async def list_users(user_repo: UserRepository = Depends(get_user_repository)):

    user_models = await user_repo.get_all()
    users = []
    for model in user_models:
        users.append(UserOut.from_db_model(model))
    return {"users": users}


@app.post("/users/delete")
async def delete_user(
    user: UserSchema,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    user_id = await user_repo.get_user_id(user.name)
    deleted_token = await token_repo.delete(user_id)
    if deleted_token:
        deleted = await user_repo.delete(user_id)
        if deleted:
            return {"detail": f"User '{user.name}' deleted successfully"}
        else:
            response.status_code = 404
            return {"detail": f"User '{user.name}' not found"}
    else:
        response.status_code = 404
        return {"detail": f"User '{user.name}' not found"}


# change from "/users/{name}" to "/users/{id}"
@app.get("/users/{id}")
async def get_user(id: str, user_repo: UserRepository = Depends(get_user_repository)):
    user = await user_repo.get_by_user_id(id)
    return {"user": UserOut.from_db_model(user)}


# include event service routes (v2 events)
app.include_router(events_router)
# include analytics routes
app.include_router(analytics_router)
# include weekly report routes
app.include_router(weekly_report_router)


# Send friend request
@app.post("/friend-request/")
async def send_friend_request(
    requester_id: str,
    addressee_id: str,
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    try:
        friendship = await repo.send_request(
            uuid.UUID(requester_id), uuid.UUID(addressee_id)
        )
        return {"detail": "Friend request sent", "friendship_id": str(friendship.id)}
    except Exception as e:
        return {"detail": str(e)}


# Accept friend request
@app.post("/friend-request/accept/")
async def accept_friend_request(
    requester_id: str,
    addressee_id: str,
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    try:
        await repo.accept_request(uuid.UUID(requester_id), uuid.UUID(addressee_id))
        return {"detail": "Friend request accepted"}
    except Exception as e:
        return {"detail": str(e)}


@app.get("/friends/{user_id}")
async def get_friends(
    user_id: str, repo: FriendshipRepository = Depends(get_friendship_repository)
):
    friends = await repo.list_friends(uuid.UUID(user_id))
    # convert UUIDs to strings
    result = [
        {
            "friendship_id": str(f.id),
            "requester_id": str(f.requester_id),
            "addressee_id": str(f.addressee_id),
            "status": f.status,
        }
        for f in friends
    ]
    return {"friends": result}


# ------------------------------------------------------------
#          Version 2 endpoints for API
#               Let us Rest Issue

# USER ENDPOINTS


# List users /v2/users/
@app.get("/v2/users/")
async def list_users_v2(user_repo: UserRepository = Depends(get_user_repository)):
    "First Endpoint: Returns the list of users without the passwords"
    user_models = await user_repo.get_all()
    users_out = []
    for model in user_models:
        users_out.append(UserOut.from_db_model(model))
    return {"users": users_out}


# Create user /v2/users/
# pretty much identical to user 1 just changed return statement
@app.post("/v2/users/", status_code=201)
async def create_user_v2(
    user: UserSchema,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
):
    # create user to check
    try:
        new_user = await user_repo.create(user.name, user.email, user.password)
        return {"user": UserOut.from_db_model(new_user)}
    except Exception:
        response.status_code = 409
        return {"detail": "User already exists"}


# Get user by id /v2/users/{user_id}
@app.get("/v2/users/{user_id}")
async def get_user_by_id_v2(
    user_id: str, user_repo: UserRepository = Depends(get_user_repository)
):
    # grab the user bu the ID
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        return {"detail": "User not found"}
    return {"user": UserOut.from_db_model(user)}


@app.put("/v2/users/{user_id}")
async def update_user_v2(
    user_id: str,
    response: Response,
    token: TokenInput,
    request: Request,
    update_in: UpdateInput,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    result = token_repo.use_token(token.jwt, request.client.host, True)
    if result is not None:
        return {"Error occurs"}
    # Converting TokenInput class to dict class
    updates = update_in.model_dump(exclude={"id", "password", "token"})
    updated_user = await user_repo.update_user(user_id, updates)
    if updated_user:
        return {"detail": f"User {user_id} is updated"}
    else:
        response.status_code = 401
        return {"detail": f"User {user_id} is not found"}


# delete user (authenticated)
@app.delete("/v2/users/{user_id}")
async def delete_user_v2(
    user_id: str,
    response: Response,
    token: TokenInput,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    result = token_repo.use_token(token.jwt, request.client.host, True)
    if result is not None:
        return {"Error occurs"}

    user_id_uuid = uuid.UUID(user_id)

    deleted_token = await token_repo.delete(user_id_uuid)
    if deleted_token:
        await user_repo.delete(user_id)
        return {"detail": f"User {user_id} is deleted"}
    else:
        response.status_code = 404
        return {"detail": f"User {user_id} not found"}


# Get user by name /v2/users/{user_name}
@app.get("/v2/users/by-name/{user_name}")
async def get_user_by_name_v2(
    user_name: str, user_repo: UserRepository = Depends(get_user_repository)
):
    """
    Get a user by their name (case insensitive).
    """
    user = await user_repo.get_by_name(user_name)
    if not user:
        return {"detail": "User not found"}
    return {"user": UserOut.from_db_model(user)}


# ----------------------------------------------------------------------
#                         Tokens and Limits


def token_response(token: str):
    return {"access_token": token}


@app.post("/v2/authentications/", status_code=201)
# This API is used when a user logs in using their new jwt token.
# This also handles authentication, creating token, and databse updating
async def list_users_token(
    body: AuthenticationInput,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    try:
        name = body.name
        password = body.password
        expiry = body.expiry
        # Validate user_id
        user_id = await user_repo.verify_user_by_name_and_password(name, password)
        user = await user_repo.get_by_user_id(user_id)
        user_tier = getattr(user, "tier", 1)
        # Compare final expiry date. This is in UTC
        utc_now = datetime.now(timezone.utc)
        local_time_zone = ZoneInfo("America/Vancouver")
        expiry_object = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=local_time_zone
        )
        expiry_utc = expiry_object.astimezone(timezone.utc)
        # Maximum duration should be time + 1 no matter the expiry date
        max_duration = utc_now + timedelta(hours=1)
        final_expiry = min(expiry_utc, max_duration).replace(microsecond=0)
        private_key = token_repo.get_private_key()
        # header, payload based on the professor's website
        if user_id is not None:
            header = {"alg": "RS256"}
            payload = {
                "sub": str(user_id),
                "exp": int(final_expiry.timestamp()),
                "tier": int(user_tier),
            }
            token = jwt.encode(header, payload, private_key)
            # create a new token and deactivate the old one if a user already has one
            await token_repo.create(user_id, token)
            result = {
                "token": {token},
            }
            return {"result": result}
    except Exception as e:
        return {"Error": f"{e}", "server time": datetime.now()}


@app.delete("/v2/authentications/")
# This function deletes a user when the user is verified
async def delete_authenticated_user(
    token: TokenInput,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    encoded = token.jwt
    private_key = token_repo.get_private_key()
    try:
        claims = jwt.decode(encoded, private_key)
        # This return none if user's input is valid
        if claims.validate() is None:
            token_repo.deactivate_token(encoded)
            return {"The authentication is successfully deleted"}
    except Exception as e:
        return {"Error:" f"{e}"}


# test API
@app.post("/v2/use_token/")
# This function verify users' token and provide a certain amount of authentication based on their tier
async def consume_token(
    token: TokenInput,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    encoded = token.jwt
    try:
        # This is when a user does not have a valid token. In this case, the user's IP address is used
        if encoded == "":
            return token_repo.use_token(encoded, request.client.host, False)
        # This is when a user has a proper token and verify their token info
        else:
            return token_repo.use_token(encoded, request.client.host, True)

    except Exception as e:
        return e


# ------------------------------------------------------------------------------------------
#                                 FRIEND REQUESTS


# Endpoint to get pending friend requests (incoming or outgoing)
@app.get("/v2/users/{user_id}/friend-requests/")
async def get_friend_requests(
    user_id: str,  # Id of the user whose request we're analyzing
    response: Response,
    q: str = Query(
        ..., pattern="^(incoming|outgoing)$"
    ),  # Choosing between incoming or outgoing requests
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    try:
        # Find the pending requests based on the direction
        user_uuid = uuid.UUID(user_id)
        # Get pending requests
        requests = await repo.get_pending_requests(user_uuid, direction=q)
        # If no requests found, return 404
        if not requests:
            response.status_code = 404
            return {"detail": "No pending friend requests found"}
        # Otherwise, return the list of requests
        return {"friend_requests": requests}
    except Exception as e:
        response.status_code = 400
        return {"detail": str(e)}


# Endpoint to create a new friend request (authenticated)
@app.post("/v2/users/{user_id}/friend-requests/")
async def create_friend_request(
    user_id: str,  # Id of the user sending the request
    token: TokenInput,
    request: FriendRequestCreate,  # Body containing the addressee id
    request_ip: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
    # token_user_id: str = Depends(require_token),
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    result = token_repo.use_token(token.jwt, request_ip.client.host, True)
    if result is not None:
        return {"Error occurs"}
    friendship = await repo.send_request(  # Call send_request method
        requester_id=uuid.UUID(
            user_id
        ),  # Requester is the user_id which is sending the request
        addressee_id=uuid.UUID(request.to),  # Addressee is the "to" in the request body
    )
    # Return success response
    return {
        "detail": "Friend request sent",
        "friendship_id": str(friendship.id),
        "from": str(friendship.requester_id),
        "to": str(friendship.addressee_id),
        "sent_timestamp": friendship.sent_timestamp.isoformat(),
        "status": friendship.status,
    }


# Endpoint to accept or reject a pending friend request (authenticated)
@app.put("/v2/users/{user_id}/friend-requests/{other_id}")
async def update_friend_request(
    user_id: str,  # Id of the user receiving the request
    other_id: str,  # Id of the user who sent the request
    token: TokenInput,
    body: RequestAccept,
    response: Response,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    # allow people logged in to update themselves
    # """Receiver accepts or rejects a pending request"""
    result = token_repo.use_token(token.jwt, request.client.host, True)
    if result is not None:
        return {"Error occurs"}
    try:
        action = body.action
        # if action wasn't valid, return error
        if action not in ["accept", "reject"]:
            response.status_code = 400
            return {"detail": "Invalid action. Must be 'accept' or 'reject'."}
        # if the action is accept, call accept_request
        if action == "accept":
            await repo.accept_request(uuid.UUID(other_id), uuid.UUID(user_id))
            return {"detail": "Friend request accepted"}
        # otherwise, delete the request
        else:
            await repo.delete_request(uuid.UUID(other_id), uuid.UUID(user_id))
            return {"detail": "Friend request rejected"}
    except Exception as e:  # Catch any other errors
        response.status_code = 400
        return {"detail": str(e)}


# Endpoint to cancel a pending friend request (authenticated)
@app.delete("/v2/users/{user_id}/friend-requests/{other_id}")
async def delete_friend_request(
    user_id: str,  # Id of the requester (who wants to cancel their request)
    other_id: str,  # Id of the adddressee
    response: Response,
    request: Request,
    token: TokenInput,
    token_repo: TokenRepository = Depends(get_token_repository),
    friend_repo: FriendshipRepository = Depends(get_friendship_repository),
):
    # allow people logged in to update themselves
    result = token_repo.use_token(token.jwt, request.client.host, True)
    if result is not None:
        return {"Error occurs"}
    """Requester cancels a pending request"""
    try:
        # Try to delete the pending request
        deleted = await friend_repo.delete_request(
            uuid.UUID(user_id), uuid.UUID(other_id)
        )
        # If no such pending request exists, return 404
        if not deleted:
            response.status_code = 404
            return {"detail": "Friend request not found"}
        # Otherwise, cancel the request
        return {"detail": "Friend request cancelled"}
    # Catch any other errors
    except Exception as e:
        response.status_code = 400
        return {"detail": str(e)}


# ------------------------------------------------------------------------------------------
#                                 V2 User FRIENDS


# List all the accepted friends for a user
@app.get("/v2/users/{user_id}/friends/")
async def list_friends_v2(
    user_id: str,  # Id of the user whose friends we want to list
    response: Response,
    friend_repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository),
):
    """List all accepted friends for a user."""
    user = await user_repo.get_by_user_id(user_id)  # Verify if the usr exists
    if not user:
        response.status_code = 404  # If not, give error
        return {"detail": "User not found"}

    friendships = await friend_repo.list_friends(uuid.UUID(user_id))
    friends = []

    for f in friendships:
        # Determine which user is a friend
        friend_id = (
            f.addressee_id if f.requester_id == uuid.UUID(user_id) else f.requester_id
        )
        friend = await user_repo.get_by_user_id(str(friend_id))
        if friend:
            friends.append(
                UserOut.from_db_model(friend)
            )  # If friend exists, add to list
    return {"friends": friends}


# Get a friend's details by their user ID
@app.get("/v2/users/{user_id}/friends/{friend_id}")
async def get_friend_by_id_v2(
    user_id: str,  # Id of the user
    friend_id: str,  # Id of the friend we want to get the details
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository),
):
    friendship = await repo.get_friend_by_id(uuid.UUID(user_id), uuid.UUID(friend_id))
    if not friendship:
        response.status_code = 404  # If no such friendship exists, return 404
        return {"detail": "User not found"}
    # Get the friend's user details
    friend = await user_repo.get_by_user_id(friend_id)
    return {"friend": UserOut.from_db_model(friend)}


# Get a friend's details by their name
@app.get("/v2/users/{user_id}/friends/by-name/{friend_name}")
async def get_friend_by_name_v2(
    user_id: str,  # Id of the user
    friend_name: str,  # Name of the friend we want to get details for
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository),
):
    friendship = await repo.get_friend_by_name(uuid.UUID(user_id), friend_name)
    if not friendship:
        response.status_code = 404
        return {"detail": "User not found"}

    friend_user = await user_repo.get_by_name(friend_name)
    return {"friend": UserOut.from_db_model(friend_user)}


# Delete a friendship by friend's user ID (authenticated)
@app.delete("/v2/users/{user_id}/friends/{friend_id}")
async def delete_friend_by_id_v2(
    user_id: str,  # Id of the user
    friend_id: str,  # Id of the friend to delete
    response: Response,
    # token_user_id: str = Depends(require_token),
    token: TokenInput,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
    friend_repo: FriendshipRepository = Depends(get_friendship_repository),
):
    # allow people logged in to update themselves
    result = token_repo.use_token(token.jwt, request.client.host, True)
    if result is not None:
        return {"Error occurs"}
    """Authenticated delete friendship by ID."""
    # Attempt to delete the friendship
    deleted = await friend_repo.delete_friendship(
        uuid.UUID(user_id), uuid.UUID(friend_id)
    )
    if not deleted:
        response.status_code = 404
        return {"detail": "User not found"}
    return {"detail": f"Friendship between {user_id} and {friend_id} deleted"}


# Delete a friendship by friend's name (authenticated)
@app.delete("/v2/users/{user_id}/friends/by-name/{friend_name}")
async def delete_friend_by_name_v2(
    user_id: str,  # Id of the user
    friend_name: str,  # Name of the friend to delete
    response: Response,
    token: TokenInput,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
    friend_repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository),
):
    # allow people logged in to update themselves
    result = token_repo.use_token(token.jwt, request.client.host, True)
    if result is not None:
        return {"Error occurs"}
    """Authenticated delete friendship by friend's name."""
    friend = await user_repo.get_by_name(friend_name)
    if not friend:
        response.status_code = 404
        return {"detail": "User not found"}

    deleted = await friend_repo.delete_friendship(uuid.UUID(user_id), friend.id)
    if not deleted:
        response.status_code = 404
        return {"detail": "Friendship not found"}

    return {"detail": f"Friendship with {friend_name} deleted"}


@app.post("/users/{id}/avatar")
async def upload_avatar(
    id: str,
    file: UploadFile = File(...),
    avatar_repo: AvatarRespository = Depends(get_avatar_repository),
):
    if not file.content_type.startswith("image/"):
        return "Invalid file type"

    try:
        content = await file.read()
        avatar_repo.save_avatar(id, content)
        return {"detail": f"Avatar uploaded for user {id}"}
    except Exception as e:
        return {"detail": f"{e}"}


@app.get("/users/{id}/avatar")
async def get_avatar(id: str):
    avatar_path = AVATAR_DIR / f"{id}.png"
    if not avatar_path.exists():
        return {"detail": "Avatar not found"}
    return FileResponse(avatar_path, media_type="image/png")


@app.get("/v2/users/{user_id}/avatar")
async def get_avatar_v2(
    user_id: str,
    response: Response,
    token: TokenInput,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    result = token_repo.use_token(token, request.client.host, True)
    if result is not None:
        return {"Error occurs"}
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": "User not found"}
    avatar_path = AVATAR_DIR / f"{user_id}.png"
    if not avatar_path.exists():
        response.status_code = 404
        return {"detail": "Avatar not found"}
    return FileResponse(avatar_path, media_type="image/png")


@app.post("/v2/users/{user_id}/avatar")
async def create_profile_picture(
    user_id: str,
    token: TokenInput,
    request: Request,
    response: Response,
    file: UploadFile = File(...),
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
    avatar_repo: AvatarRespository = Depends(get_avatar_repository),
):
    result = token_repo.use_token(token, request.client.host, True)
    if result is not None:
        return {"Error occurs"}

    if not file.content_type.startswith("image/"):
        return "Invalid file type"

    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": "User not found"}
    try:
        content = await file.read()
        avatar_repo.save_avatar(user_id, content)
        return {"detail": f"Avatar uploaded for user {user_id}"}
    except Exception as e:
        return {"detail": f"{e}"}


@app.post("/users/{user_id}/avatar")
async def update_profile_picture(
    user_id: str,
    response: Response,
    file: UploadFile = File(...),
    user_repo: UserRepository = Depends(get_user_repository),
    avatar_repo: AvatarRespository = Depends(get_avatar_repository),
):

    if not file.content_type.startswith("image/"):
        return "Invalid file type"

    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": "User not found"}

    avatar_path = AVATAR_DIR / f"{user_id}.png"
    if not avatar_path.exists():
        response.status_code = 404
        return {"detail": "Avatar not found"}
    try:
        content = await file.read()
        avatar_repo.save_avatar(user_id, content)
        return {"detail": f"Avatar updated for user {user_id}"}
    except Exception as e:
        return {"detail": f"{e}"}


@app.post("/v2/users/{user_id}/avatar")
async def update_authenticated_user_profile_picture(
    user_id: str,
    request: Request,
    response: Response,
    token: TokenInput,
    file: UploadFile = File(...),
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
    avatar_repo: AvatarRespository = Depends(get_avatar_repository),
):
    try:
        result = token_repo.use_token(token, request.client.host, True)
        if result is not None:
            return {"Error occurs"}

        if not file.content_type.startswith("image/"):
            return "Invalid file type"

        user = await user_repo.get_by_user_id(user_id)
        if not user:
            response.status_code = 404
            return {"detail": "User not found"}

        avatar_path = AVATAR_DIR / f"{user_id}.png"
        if not avatar_path.exists():
            response.status_code = 404
            return {"detail": "Avatar not found"}
        try:
            content = await file.read()
            avatar_repo.save_avatar(user_id, content)
            return {"detail": f"Avatar updated for user {user_id}"}
        except Exception as e:
            return {"detail": f"{e}"}
    except Exception as e:
        return {"detail": f"{e}"}


@app.delete("/v2/users/{user_id}/avatar")
async def delete_profile_picture(
    user_id: str,
    token: TokenInput,
    request: Request,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
    avatar_repo: AvatarRespository = Depends(get_avatar_repository),
):
    result = token_repo.use_token(token.jwt, request.client.host, True)
    if result is not None:
        return {"Error occurs"}
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": "User not found"}
    deleted = avatar_repo.delete_avatar(user_id)
    if not deleted:
        response.status_code = 404
        return {"detail": "Avatar not found"}
    return {"detail": f"Avatar deleted for user {user_id}"}


# ------------------------------------------------
# Adaptive Session Length


# Get completed study sessions and completion rate
@app.post("/v2/users/{user_id}/completed-sessions")
async def get_completed_sessions(user_id: UUID, db: Session = Depends(get_db)):
    stmt = select(StudySession).where(StudySession.user_id == user_id)
    result = db.execute(stmt)
    sessions = result.scalars().all()

    total_sessions = len(sessions)
    completed_sessions = sum(1 for s in sessions if s.completed)
    # Calculate completion rate by dividing completed sessions by total sessions
    completion_rate = completed_sessions / total_sessions if total_sessions > 0 else 0
    return {
        "user_id": str(user_id),
        "completed_sessions": completed_sessions,
        "total_sessions": total_sessions,
        "completion_rate": completion_rate,
    }


# Determine next session's length based on completion rate
@app.post("/v2/users/{user_id}/next-session-length")
async def get_next_session_length(user_id: UUID, db: Session = Depends(get_db)):
    stmt = select(StudySession).where(StudySession.user_id == user_id)
    result = db.execute(stmt)
    sessions = result.scalars().all()

    total_sessions = len(sessions)
    completed_sessions = sum(1 for s in sessions if s.completed)

    completion_rate = completed_sessions / total_sessions if total_sessions > 0 else 0

    # Base duration (default 25 or last session)
    if sessions:
        last_session = max(sessions, key=lambda s: s.timestamp)
        base_duration = last_session.duration
    else:
        base_duration = 25

    # Adjust next session duration based on completion rate
    if completion_rate > 0.9:
        next_duration = base_duration * 1.1
    elif completion_rate < 0.6:
        next_duration = base_duration * 0.9
    else:
        next_duration = base_duration

    return {
        "user_id": str(user_id),
        "base_duration": base_duration,
        "completion_rate": completion_rate,
        "next_session_duration": round(next_duration, 2),
    }


active_sessions = {}


@app.post("/v2/users/{user_id}/start-timer")
async def start_timer(
    user_id: str,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
    weekly_repo: WeeklyStatsRepository = Depends(get_weekly_stats_repository),
):
    # starting a study timenr and logging start time

    # check if the user exts by getting by id
    # if it doesnt exist return error message
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": f"User with ID {user_id} not found"}

    # if the user is in the active sessions thing, then that means timer is created and dont create a new one
    if user_id in active_sessions:
        response.status_code = 400
        return {"detail": f"Timer already running for user {user.name}"}

    # run the session and recored the start time
    active_sessions[user_id] = datetime.now()

    weekly_repo.increment_session_count(uuid.UUID(user_id), completed=False)

    return {"detail": f"Started timer for user {user.name}"}


@app.post("/v2/users/{user_id}/stop-timer")
async def stop_timer(
    user_id: str,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
    weekly_repo: WeeklyStatsRepository = Depends(get_weekly_stats_repository),
):
    # this function will stop the time, and increment the total_minutes

    # check if the user ecists
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": f"User with ID {user_id} not found"}

    # check if the user has a timer active in our active_sessions
    if user_id not in active_sessions:
        response.status_code = 400
        return {"detail": f"No active timer found for user {user.name}"}

    # actually calculate the time, by getting time - the time it first started in start_timer
    # create a variable that I can subtract from, by grabbing the start time
    start_time = active_sessions.pop(user_id)
    elapsed_seconds = int((datetime.now() - start_time).total_seconds())
    elapsed_minutes = int(elapsed_seconds / 60)

    if elapsed_minutes < 1:
        response.status_code = 400
        return
        {
            "detail": f"Timer too short. Ran for {elapsed_seconds} seconds, need at least 60 seconds (1 minute)."
        }

    # update the user by calling our increment minutes function
    updated_user = user_repo.increment_minutes(user_id, elapsed_seconds)

    # To Track Weekly Stats
    weekly_repo.add_minutes_to_week(uuid.UUID(user_id), elapsed_minutes)
    weekly_repo.increment_session_count(uuid.UUID(user_id), completed=True)

    return {
        "detail": f"Stopped timer for {user.name}. Added {elapsed_seconds} seconds.",
        "elapsed_minutes": elapsed_minutes,
        "total_minutes": round(updated_user.total_seconds / 60, 1),
    }


@app.get("/v2/leaderboard")
async def get_leaderboard(
    user_repo: UserRepository = Depends(get_user_repository),
):
    # this function will return a leaderboard in descending order

    users = user_repo.get_leaderboard()

    def leaderboard_color(rank: int):
        if rank == 1:
            return "#FFD700"  # Ggold colour
        if rank == 2:
            return "#C0C0C0"  # silver
        if rank == 3:
            return "#CD7F32"  # bronze
        return "#FFFFFF"  # white

    # slightly changed so i can add colour
    leaderboard = []

    for idx, user in enumerate(users):
        rank = idx + 1
        leaderboard.append(
            {
                "rank": rank,
                "name": user.name,
                "email": user.email,
                "total_seconds": user.total_seconds,
                "color": leaderboard_color(rank),
                "is_first": rank == 1,  # this imma use for crown emoji
            }
        )

    return {"leaderboard": leaderboard}


ui.run_with(
    app,
    mount_path="/",
    favicon="👤",
    title="StudyQuest",
    storage_secret="private_key",
)
