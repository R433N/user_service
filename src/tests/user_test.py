import sys
import os
import pytest
from datetime import datetime, timezone, timedelta
import uuid
import user_service.api as api
from starlette.responses import Response



sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from user_service.password import Password

from user_service.password import Password



def test_valid_password():
    # arrange
    plain_password = "1234"
    hashed_password = Password.get_password_hash(plain_password)
    expected_result = True

    # act
    actual_result = Password.verify_password(plain_password, hashed_password)

    # assert
    assert expected_result == actual_result


def test_hashed_passowrd():
    # arrange
    plain_password = "1234"
    expected_result = True
    hashed_password = "$argon2id$v=19$m=65536,t=3,p=4$CgNC7xyPP5srU77c+rDSZw$vpGh0NnmiCXjTOG475u9huoYuO/Bs16/+e3LN/q8/ww"

    # act
    actual_result = Password.verify_password(plain_password, hashed_password)

    # assert
    assert expected_result == actual_result


def test_same_hashed_passowrd():
    # arrange
    plain_password = "1234"
    expected_result = True
    hashed_password = "$argon2id$v=19$m=65536,t=3,p=4$9+sqVfiFClUF+aXa6O/M6Q$yl7kWNYPjZnGggbj4fbo1XD5Mhirn8Zinq4IDskgdPc"

    # act
    actual_result = Password.verify_password(plain_password, hashed_password)

    # assert
    assert expected_result == actual_result


def test_verify_wrong_password_returns_false():
    # arrange
    plain_password = "1234"
    wrong_password = "12345"
    hashed_password = Password.get_password_hash(plain_password)
    expected_result = False

    # act
    actual_result = Password.verify_password(wrong_password, hashed_password)

    # assert
    assert expected_result == actual_result


def test_empty_password():
    # arrange
    plain_password = ""
    hashed_password = Password.get_password_hash(plain_password)
    expected_result = True

    # act
    actual_result = Password.verify_password(plain_password, hashed_password)

    # assert
    assert expected_result == actual_result


def test_password_with_spaces():
    # arrange
    plain_password = "  p  a  ss w ord  "
    hashed_password = Password.get_password_hash(plain_password)
    expected_result = True

    # act
    actual_result = Password.verify_password(plain_password, hashed_password)

    # assert
    assert expected_result == actual_result


def test_different_hashes():
    # arrange
    plain_password = "testpassword"
    # act
    hash1 = Password.get_password_hash(plain_password)
    hash2 = Password.get_password_hash(plain_password)

    # assert
    assert hash1 != hash2
    assert Password.verify_password(plain_password, hash1)
    assert Password.verify_password(plain_password, hash2)


# def test_create_user(client):
#     # arrange
#     name = "foobar"
#     email = "foobar@gmail.com"
#     password = "1234"
#     tier = 1
#     # act
#     # request
#     response = client.post(
#         "/users/",
#         json={"name": name, "email": email, "password": password},
#     )
#     id = response.json()["user"]["id"]
#     # assert
#     assert response.status_code == 201
#     # response
#     assert response.json() == {
#         "user": {"id": id, "name": name, "email": email, "tier": tier}
#     }
