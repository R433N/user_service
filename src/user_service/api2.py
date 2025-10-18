# from fastapi import FastAPI, Depends, Response, APIRouter
# import logging
# from admin.main import ui
# from .models.user import UserOut, UserRepository, UserSchema, get_user_repository
# from .models.user import get_friendship_repository, FriendshipRepository
# import uuid

# app2 = APIRouter()


# @app2.get("/v2/", tags=["v2"])
# async def root():
#     return {"message": "Hello world"}


# @app2.get("/v2/", tags=["v2"])
# async def list_users(user_repo: UserRepository = Depends(get_user_repository)):
#     user_models = await user_repo.get_all()
#     users = []
#     for model in user_models:
#         users.append(UserOut.from_db_model(model))
#     return {"users": users}
