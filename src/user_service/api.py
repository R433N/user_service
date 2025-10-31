from fastapi import FastAPI, Depends, Response
import logging

from ..admin.main import ui
from .models.user import UserOut, UserRepository, UserSchema, get_user_repository

from src.event_service.event_routes import router as events_router

from .models.user import get_friendship_repository, FriendshipRepository
from src.event_service.user_analytics.analytics_routes import router as analytics_router
import uuid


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

# include event service routes (v2 events)
app.include_router(events_router)
#include analytics routes
app.include_router(analytics_router)

# Send friend request
@app.post("/friend-request/")
async def send_friend_request(
    requester_id: str,
    addressee_id: str,
    repo: FriendshipRepository = Depends(get_friendship_repository)
):
    try:
        friendship = await repo.send_request(uuid.UUID(requester_id), uuid.UUID(addressee_id))
        return {"detail": "Friend request sent", "friendship_id": str(friendship.id)}
    except Exception as e:
        return {"detail": str(e)}
    
# Accept friend request
@app.post("/friend-request/accept/")
async def accept_friend_request(
    requester_id: str,
    addressee_id: str,
    repo: FriendshipRepository = Depends(get_friendship_repository)
):
    try:
        await repo.accept_request(uuid.UUID(requester_id), uuid.UUID(addressee_id))
        return {"detail": "Friend request accepted"}
    except Exception as e:
        return {"detail": str(e)}

@app.get("/friends/{user_id}")
async def get_friends(user_id: str, repo: FriendshipRepository = Depends(get_friendship_repository)):
    friends = await repo.list_friends(uuid.UUID(user_id))
    # convert UUIDs to strings
    result = [
        {
            "friendship_id": str(f.id),
            "requester_id": str(f.requester_id),
            "addressee_id": str(f.addressee_id),
            "status": f.status
        }
        for f in friends
    ]
    return {"friends": result}
