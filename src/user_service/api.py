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
