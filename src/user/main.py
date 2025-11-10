from fastapi import Depends
from nicegui import ui
import logging
import os
from dotenv import load_dotenv
from user_service.models.user import UserRepository, UserOut, get_user_repository
from user_service.models.token import get_token_repository, TokenRepository

logger = logging.getLogger("uvicorn.error")

# routers/users.py
from fastapi import APIRouter

router = APIRouter()


@router.get("/user/", tags=["user"])
async def read_users():
    return [{"username": "Rick"}, {"username": "Morty"}]


# @ui.page("/")
# async def index(
#     user_repo: UserRepository = Depends(get_user_repository),
#     token_repo: TokenRepository = Depends(get_token_repository),
# ):
#     ui.label("All Usders")
