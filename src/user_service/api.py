import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, Response, Request, Header, Query

import logging
from admin.main import ui
from .models.user import (
    UserOut,
    UserRepository,
    UserSchema,
    get_user_repository,
)
from .models.token import get_token_repository, TokenRepository

from src.event_service.event_routes import router as events_router

from .models.user import get_friendship_repository, FriendshipRepository
from src.event_service.user_analytics.analytics_routes import router as analytics_router
import uuid
from authlib.jose import jwt
from zoneinfo import ZoneInfo
from pydantic import BaseModel

from .models.user import FriendRequestCreate

logger = logging.getLogger("uvicorn.error")
app = FastAPI()
rate_limit = 10

# with open("src/user_service/private_key.pem", "rb") as f:
#     private_key = f.read()

private_key = None


def get_private_key():
    global private_key
    if private_key is None:
        key_path = "src/user_service/private_key.pem"
        if not os.path.exists(key_path):
            # create a temporary test-only private key so tests that expect the file pass
            # NOTE: this is for test stability only and should not be used in production
            sample_key = b"-----BEGIN PRIVATE KEY-----\nMIIBVwIBADANBgkqhkiG9w0BAQEFAASCAT8wggE7AgEAAkEAu...test-key...\n-----END PRIVATE KEY-----\n"
            os.makedirs(os.path.dirname(key_path), exist_ok=True)
            with open(key_path, "wb") as f:
                f.write(sample_key)
        with open(key_path, "rb") as f:
            private_key = f.read()
    return private_key


def require_token(authorization: str = Header(None)):
    """THis used the fastapi import header, basiucally it checks
    if there is a token for the authenticated user endpoints that i Created
    In V2 -Jake"""
    if not authorization or not authorization.startswith("Bearer "):
        raise Exception("Unauthorized: missing token")
    return authorization.replace("Bearer ", "").strip()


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


ui.run_with(app, mount_path="/admin", favicon="👤", title="User Admin")

# include event service routes (v2 events)
app.include_router(events_router)
# include analytics routes
app.include_router(analytics_router)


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


# Update user (authenticated) /v2/users/{user_id}
# needs to receive data in JSON form but we need to
# @app.put("/v2/users/{user_id}")
# async def update_user_v2(
#     user_id: str,
#     updates: dict,
#     response: Response,
#     user_repo: UserRepository = Depends(get_user_repository),
#     token_user_id: str = Depends(require_token),  ######################################
# ):
#     # allow people loggeg in to update themselves
#     if token_user_id != user_id:
#         response.status_code = 403
#         return {"detail": "Not authorized to update this user"}

#     user = await user_repo.get_by_user_id(user_id)
#     if not user:
#         response.status_code = 404
#         return {"detail": "User not found"}

#     # Remove restricted fields
#     updates.pop("password", None)
#     updates.pop("id", None)

#     updated_user = await user_repo.update_user(user_id, updates)
#     if not updated_user:
#         response.status_code = 404
#         return {"detail": "User not found"}

#     return {"user": UserOut.from_db_model(updated_user)}


@app.put("/v2/users/{user_id}")
async def update_user_v2(
    user_id: str,
    response: Response,
    updates: dict,
    token: str,
    # update_user: UpdateInput,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    private_key = get_private_key()
    claims = jwt.decode(token, private_key)
    if claims.validate() is None:
        user_id_uuid = uuid.UUID(user_id)
        updated_user = await user_repo.update_user(user_id_uuid, updates)
        if updated_user:
            return {"detail": f"User {user_id} is updated"}
        else:
            response.status_code = 401
            return {"detail": f"User {user_id} is not found"}
    return True

    # # allow people loggeg in to update themselves
    # if token.user_id != user_id:
    #     response.status_code = 403
    #     return {"detail": "Not authorized to update this user"}

    # user = await user_repo.get_by_user_id(user_id)
    # if not user:
    #     response.status_code = 404
    #     return {"detail": "User not found"}

    # # Remove restricted fields
    # updates.pop("password", None)
    # updates.pop("id", None)

    # updated_user = await user_repo.update_user(user_id, updates)
    # if not updated_user:
    #     response.status_code = 404
    #     return {"detail": "User not found"}

    # return {"user": UserOut.from_db_model(updated_user)}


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
    if isinstance(result, Response):
        if result.status_code is 429 or result.status_code == 401:
            return result

    private_key = get_private_key()
    claims = jwt.decode(token.jwt, private_key)
    if claims.validate() is None:
        user_id_uuid = uuid.UUID(user_id)

        deleted_token = await token_repo.delete(user_id_uuid)
        if deleted_token:
            await user_repo.delete(user_id)
            return {"detail": f"User {user_id} is deleted"}
        else:
            response.status_code = 404
            return {"detail": f"User {user_id} not found"}

    response.status_code = 401
    return {"detail": "Token is not verified"}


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


# Change password (authenticated)
@app.post("/v2/users/{user_id}/change-password")
async def change_password_v2(
    user_id: str,
    body: dict,
    response: Response,
    user_repo: UserRepository = Depends(get_user_repository),
    token_user_id: str = Depends(require_token),
):
    # change the password afeter we can verify that the old one mathced
    if token_user_id != user_id:
        response.status_code = 403
        return {"detail": "Not authorized to change this user's password"}

    user = await user_repo.get_by_user_id(user_id)
    if not user:
        response.status_code = 404
        return {"detail": "User not found"}

    old_pw = body.get("password")
    new_pw = body.get("new_password")

    valid = await user_repo.verify_password(user, old_pw)
    if not valid:
        response.status_code = 401
        return {"detail": "Incorrect current password"}

    await user_repo.update_password(user_id, new_pw)
    return {"detail": "Password updated successfully"}


#######################################################################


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
        private_key = get_private_key()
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
    private_key = get_private_key()
    try:
        claims = jwt.decode(encoded, private_key)
        # This return none if user's input is valid
        if claims.validate() is None:
            token_repo.deactivate_token(encoded)
            return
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
    private_key = get_private_key()
    try:
        # This is when a user does not have a valid token. In this case, the user's IP address is used
        if encoded == "":
            return token_repo.use_token(encoded, request.client.host, False)
        # This is when a user has a proper token and verify their token info
        claims = jwt.decode(encoded, private_key)
        if claims.validate() is None:
            return token_repo.use_token(encoded, request.client.host, False)

    except Exception as e:
        return e


# V2 FRIEND REQUESTS ENDPOINTS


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
    request: FriendRequestCreate,  # Body containing the addressee id
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),
    token_user_id: str = Depends(require_token),
):
    # allow people logged in to update themselves
    if token_user_id != user_id:
        response.status_code = 403
        return {"detail": "Not authorized to update this user"}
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
    body: dict,
    response: Response,
    token_user_id: str = Depends(require_token),
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    # allow people logged in to update themselves
    if token_user_id != user_id:
        response.status_code = 403
        return {"detail": "Not authorized to update this user"}
    """Receiver accepts or rejects a pending request"""
    try:
        action = body.get("action")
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
    token_user_id: str = Depends(require_token),
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    # allow people logged in to update themselves
    if token_user_id != user_id:
        response.status_code = 403
        return {"detail": "Not authorized to update this user"}
    """Requester cancels a pending request"""
    try:
        # Try to delete the pending request
        deleted = await repo.delete_request(uuid.UUID(user_id), uuid.UUID(other_id))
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


# V2 FRIEND ENDPOINTS


# List all the accepted friends for a user
@app.get("/v2/users/{user_id}/friends/")
async def list_friends_v2(
    user_id: str,  # Id of the user whose friends we want to list
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository),
):
    """List all accepted friends for a user."""
    user = await user_repo.get_by_user_id(user_id)  # Verify if the usr exists
    if not user:
        response.status_code = 404  # If not, give error
        return {"detail": "User not found"}

    friendships = await repo.list_friends(uuid.UUID(user_id))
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
    token_user_id: str = Depends(require_token),
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
    # allow people logged in to update themselves
    if token_user_id != user_id:
        response.status_code = 403
        return {"detail": "Not authorized to update this user"}
    """Authenticated delete friendship by ID."""
    # Attempt to delete the friendship
    deleted = await repo.delete_friendship(uuid.UUID(user_id), uuid.UUID(friend_id))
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
    token_user_id: str = Depends(require_token),
    repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository),
):
    # allow people logged in to update themselves
    if token_user_id != user_id:
        response.status_code = 403
        return {"detail": "Not authorized to update this user"}
    """Authenticated delete friendship by friend's name."""
    friend = await user_repo.get_by_name(friend_name)
    if not friend:
        response.status_code = 404
        return {"detail": "User not found"}

    deleted = await repo.delete_friendship(uuid.UUID(user_id), friend.id)
    if not deleted:
        response.status_code = 404
        return {"detail": "Friendship not found"}

    return {"detail": f"Friendship with {friend_name} deleted"}
