from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, Response, Request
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
import uuid
from authlib.jose import jwt
from typing import Dict
from zoneinfo import ZoneInfo
from pydantic import BaseModel

from fastapi import Response, Query
from .models.user import FriendRequestCreate
from decouple import config

logger = logging.getLogger("uvicorn.error")
app = FastAPI()
rate_limit = 10

with open("src/user_service/private_key.pem", "rb") as f:
    key = f.read()


class TokenInput(BaseModel):
    name: str
    password: str
    expiry: str


class TokenDeleteInput(BaseModel):
    jwt: str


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
):
    deleted = await user_repo.delete(user.name)
    if deleted:
        return {"detail": f"User '{user.name}' deleted successfully"}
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
def token_response(token: str):
    return {"access_token": token}


@app.post("/v2/authentications/", status_code=201)
async def list_users(
    body: TokenInput,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    try:
        name = body.name
        password = body.password
        expiry = body.expiry
        user_id = await user_repo.verify_user_by_name_and_password(name, password)
        user = await user_repo.get_by_user_id(user_id)
        user_tier = getattr(user, "tier", 1)
        utc_now = datetime.now(timezone.utc)
        local_time_zone = ZoneInfo("America/Vancouver")
        expiry_object = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=local_time_zone
        )
        expiry_utc = expiry_object.astimezone(timezone.utc)

        max_duration = utc_now + timedelta(hours=1)
        final_expiry = min(expiry_utc, max_duration).replace(microsecond=0)

        if user_id is not None:
            header = {"alg": "RS256"}
            payload = {
                "sub": str(user_id),
                "exp": int(final_expiry.timestamp()),
                "tier": int(user_tier),
            }
            token = jwt.encode(header, payload, key)
            await token_repo.create(user_id, token)
            final_expiry_str = datetime.strftime(final_expiry, "%Y-%m-%d %H:%M:%S")
            result = {
                # "name": f"User name: {name}",
                # "password": f"Password: {password}",
                # "expiry": f"date: {final_expiry_str}",
                # "claim": f"issue: {claim_result}",
                "token": {token},
            }
            return {"result": result}
    except Exception as e:
        return {"Error": f"{e}", "server time": datetime.now()}


@app.delete("/v2/authentications/")
async def delete_authenticated_user(
    token: TokenDeleteInput,  # = Query(..., alias="jwt"),
    # body: TokenDeleteInput,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    encoded = token.jwt
    try:
        claims = jwt.decode(encoded, key)
        if claims.validate() == None:
            await token_repo.deactivate_token(encoded)
            return
    except Exception as e:
        return {"Error:" f"{e}"}


# test API
@app.post("/v2/use_token/")
async def consume_token(
    token: TokenDeleteInput,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    encoded = token.jwt
    try:
        if encoded == "":
            return await token_repo.use_token(encoded, request.client.host)
        claims = jwt.decode(encoded, key)
        if claims.validate() == None:
            return await token_repo.use_token(encoded, request.client.host)

    except Exception as e:
        return e

# v2 Friend request endpoints
# Endpoint to get pending friend requests (incoming or outgoing)
@app.get("/v2/users/{user_id}/friend-requests/")
async def get_friend_requests(
    user_id: str,     # Id of the user whose request we're analyzing
    response: Response,
    q: str = Query(..., pattern="^(incoming|outgoing)$"),   # Choosing between incoming or outgoing requests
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


# Endpoint to create a new friend request
@app.post("/v2/users/{user_id}/friend-requests/")
async def create_friend_request(
    user_id: str,       # Id of the user sending the request
    request: FriendRequestCreate,       # Body containing the addressee id
    repo: FriendshipRepository = Depends(get_friendship_repository)     
):   
    friendship = await repo.send_request(      # Call send_request method
        requester_id=uuid.UUID(user_id),       # Requester is the user_id which is sending the request
        addressee_id=uuid.UUID(request.to)     # Addressee is the "to" in the request body
    )
    # Return success response
    return {
        "detail": "Friend request sent",
        "friendship_id": str(friendship.id),
        "from": str(friendship.requester_id),
        "to": str(friendship.addressee_id),
        "sent_timestamp": friendship.sent_timestamp.isoformat(),
        "status": friendship.status
    }


# Endpoint to accept or reject a pending friend request
@app.put("/v2/users/{user_id}/friend-requests/{other_id}")
async def update_friend_request(
    user_id: str,   # Id of the user receiving the request
    other_id: str,  # Id of the user who sent the request
    body: dict,
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),  
):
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
    except Exception as e:    # Catch any other errors
        response.status_code = 400
        return {"detail": str(e)}


# Endpoint to cancel a pending friend request
@app.delete("/v2/users/{user_id}/friend-requests/{other_id}")
async def delete_friend_request(
    user_id: str,     # Id of the requester (who wants to cancel their request)
    other_id: str,    # Id of the adddressee
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),
):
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
    
# v2 Friends endpoints
# List all the accepted friends for a user
@app.get("/v2/users/{user_id}/friends/")
async def list_friends_v2(
    user_id: str,  # Id of the user whose friends we want to list
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),  
    user_repo: UserRepository = Depends(get_user_repository)   
):
    """List all accepted friends for a user."""
    user = await user_repo.get_by_user_id(user_id)     # Verify if the usr exists
    if not user:    
        response.status_code = 404    # If not, give error
        return {"detail": "User not found"} 

    friendships = await repo.list_friends(uuid.UUID(user_id))  
    friends = []

    for f in friendships:
        # Determine which user is a friend
        friend_id = f.addressee_id if f.requester_id == uuid.UUID(user_id) else f.requester_id
        friend = await user_repo.get_by_user_id(str(friend_id))
        if friend:
            friends.append(UserOut.from_db_model(friend))  # If friend exists, add to list
    return {"friends": friends}

# Get a friend's details by their user ID
@app.get("/v2/users/{user_id}/friends/{friend_id}")
async def get_friend_by_id_v2(
    user_id: str,       # Id of the user
    friend_id: str,     # Id of the friend we want to get the details
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),   
    user_repo: UserRepository = Depends(get_user_repository)
):
    friendship = await repo.get_friend_by_id(uuid.UUID(user_id), uuid.UUID(friend_id))
    if not friendship:
        response.status_code = 404        # If no such friendship exists, return 404
        return {"detail": "User not found"} 
    # Get the friend's user details
    friend = await user_repo.get_by_user_id(friend_id)
    return {"friend": UserOut.from_db_model(friend)}

# Get a friend's details by their name
@app.get("/v2/users/{user_id}/friends/by-name/{friend_name}")
async def get_friend_by_name_v2(
    user_id: str,         # Id of the user
    friend_name: str,     # Name of the friend we want to get details for
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository)
):
    friendship = await repo.get_friend_by_name(uuid.UUID(user_id), friend_name)
    if not friendship:
        response.status_code = 404
        return {"detail": "User not found"} 

    friend_user = await user_repo.get_by_name(friend_name)
    return {"friend": UserOut.from_db_model(friend_user)}

# Delete a friendship by friend's user ID
@app.delete("/v2/users/{user_id}/friends/{friend_id}")
async def delete_friend_by_id_v2(
    user_id: str,         # Id of the user
    friend_id: str,       # Id of the friend to delete  
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository)
):
    """Authenticated delete friendship by ID."""
    # Attempt to delete the friendship
    deleted = await repo.delete_friendship(uuid.UUID(user_id), uuid.UUID(friend_id))
    if not deleted:
        response.status_code = 404
        return {"detail": "User not found"} 
    return {"detail": f"Friendship between {user_id} and {friend_id} deleted"}

# Delete a friendship by friend's name
@app.delete("/v2/users/{user_id}/friends/by-name/{friend_name}")
async def delete_friend_by_name_v2(
    user_id: str,             # Id of the user
    friend_name: str,         # Name of the friend to delete
    response: Response,
    repo: FriendshipRepository = Depends(get_friendship_repository),
    user_repo: UserRepository = Depends(get_user_repository)
):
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