# import pytest

# from fastapi.testclient import TestClient
# from sqlalchemy.orm import Session
# from sqlalchemy import create_engine, text
# from ..user_service.models.user import Base, User, UserRepository, get_user_repository
# from user_service.password import Password


# def test_valid_password():
#     # arrange
#     plain_password = "1234"
#     hashed_password = Password.get_password_hash(plain_password)
#     expected_result = True

#     # act
#     actual_result = Password.verify_password(plain_password, hashed_password)

#     # assert
#     assert expected_result == actual_result


# def test_hashed_passowrd():
#     # arrange
#     plain_password = "1234"
#     expected_result = True
#     hashed_password = "$argon2id$v=19$m=65536,t=3,p=4$CgNC7xyPP5srU77c+rDSZw$vpGh0NnmiCXjTOG475u9huoYuO/Bs16/+e3LN/q8/ww"

#     # act
#     actual_result = Password.verify_password(plain_password, hashed_password)

#     # assert
#     assert expected_result == actual_result


# def test_same_hashed_passowrd():
#     # arrange
#     plain_password = "1234"
#     expected_result = True
#     hashed_password = "$argon2id$v=19$m=65536,t=3,p=4$9+sqVfiFClUF+aXa6O/M6Q$yl7kWNYPjZnGggbj4fbo1XD5Mhirn8Zinq4IDskgdPc"

#     # act
#     actual_result = Password.verify_password(plain_password, hashed_password)

#     # assert
#     assert expected_result == actual_result
