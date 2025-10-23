import datetime
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, Response
import logging
from admin.main import ui
from .models.user import UserOut, UserRepository, UserSchema, get_user_repository, User
from .models.user import get_friendship_repository, FriendshipRepository
import uuid
from authlib.jose import jwt


import time
from typing import Dict

from decouple import config

logger = logging.getLogger("uvicorn.error")
app = FastAPI()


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
    name: str,
    password: str,
    expiry: str,
    user_repo: UserRepository = Depends(get_user_repository),
):
    try:
        expiry_object = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S")

        key_val = "kefgdgfdy"
        user_id = await user_repo.verify_user_by_name_and_password(name, password)

        if user_id is not None:
            header = {"alg": "HS256"}
            payload = {
                "sub": str(user_id),
                "exp": int(expiry_object.timestamp()),
            }
            encoded_jwt = jwt.encode(header, payload, key_val)
            claims = jwt.decode(encoded_jwt, key_val)
            claim_result = claims.validate()
            result = {
                "name": f"User name: {name}",
                "password": f"Password: {password}",
                "expiry": f"date: {expiry}",
                "claim": f"issue: {claim_result}",
            }
            return {"result": result}
    except Exception as e:
        {f"Error: {e}"}
        return "User doesnt exisits"


@app.post("/v2/authentications/delete")
async def delete_authenticated_user(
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
