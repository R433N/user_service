from typing import List
from fastapi import FastAPI, Depends, Response
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from pydantic import TypeAdapter
import logging

from admin.main import ui
from .models.user import UserRepository, UserSchema, get_user_repository
from sqlalchemy import Column, Integer, String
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
        return {"user": UserSchema.from_db_model(new_user)}
    except IntegrityError as e:
        response.status_code = 409
        return {"detail": "Item already exists"}


@app.get("/users/")
async def list_users(user_repo: UserRepository = Depends(get_user_repository)):

    user_models = await user_repo.get_all()
    users = []
    for model in user_models:
        users.append(UserSchema.from_db_model(model))
    for user in users:
        user.password = "Unable to observe"
    return {"users": users}


# TODO: Change comment 이거 원래 name이였는데 user_id로 바꾸는거임
@app.get("/users/{id}")
async def get_user(id: str, user_repo: UserRepository = Depends(get_user_repository)):
    # TODO: Add comment
    user = await user_repo.get_by_user_id(id)
    user.password = "Unable to observe"
    return {"user": user}


ui.run_with(app, mount_path="/admin", favicon="👤", title="User Admin")
