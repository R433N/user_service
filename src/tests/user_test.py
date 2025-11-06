import sys
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, text
from user_service.models.user import Base, UserRepository, get_user_repository
from uuid import uuid4
from user_service.api import app
from user_service.password import Password
from datetime import datetime, timezone


sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

client = TestClient(app)
os.environ["DATABASE_HOST"] = "localhost"
os.environ["DATABASE_USER"] = "test"
os.environ["DATABASE_PASSWORD"] = "test"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"


@pytest.fixture(scope="function")
def engine():
    engine = create_engine("sqlite:///:memory:?check_same_thread=False")
    Base.metadata.create_all(bind=engine)
    yield engine


@pytest.fixture(scope="function")
def session(engine):
    conn = engine.connect()
    conn.begin()
    db = Session(bind=conn)
    yield db
    db.rollback()
    conn.close()


@pytest.fixture(scope="function")
def repo(session):
    yield UserRepository(session)


@pytest.fixture(scope="function")
def client(repo):
    app.dependency_overrides[get_user_repository] = lambda: repo
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="function")
def created_user(session):
    user_data = {
        "id": str(uuid4()),
        "name": "foo",
        "email": "foo@gmail.com",
        "tier": 1,
    }
    session.execute(
        text(
            "INSERT INTO users (id, name, email, password, tier) VALUES (:id, :name, :email, '1234', :tier)"
        ),
        user_data,
    )
    session.commit()
    return user_data


@pytest.fixture(scope="function")
def created_token(session, created_user):
    user_id = created_user["id"]
    token_id = str(uuid4())
    token_data = {
        "id": token_id,
        "user_id": user_id,  # created_user["id"],
        "jwt": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJiMzEwMmEzYi1iYjA5LTRlY2YtOGJmZS1mNjA5ZTdiY2ZkZjYiLCJleHAiOjE3NjE4NDY4MTUsInRpZXIiOjF9.yKqJVJFYakTMAuH6Qq3uIEVB_2jX2SQJGLK4QG0OpFBS3xVY-0pbzBLxbjzer-COm5v_fN2K83dbmfzJFOv6Vb6mzWD7WZT3wQYvp2p44JGYO-fSEwCfvSUgYkJfSgW9vFoV9xLj6eFLEewTkTe3LF0GJd4ItfYFuhKj-dgLFVIiL1Fd_bQvbR9IbCClzzswa0W0OHoM0ESY7a_5O5trsgi7iGEojgqlFnev7uignNpbDWClYEkfwBDtAiZHm-uDVFIX6z4cn4ccp5jwzRoAERfks9MNHErSq2Z1OvQ0NjNmMxGeqedWXbLGjchu9zEoyBlQgIE6bwplj_LptBuWGMtuR2sDRi4A4kVzBXc-FTU6IBowRaJbTV7tDVCY_y4nWRzFltJ9CAQJLTiucDIdb5I1Qhp_Dav7RhiBUK5K1BrDGwaCu58iNV2Tb4kk61jK3HE2RjWP3SCj2DBMZQMgY8MRpVxMpPqy-YvsGeCD40dN0d8CkIrj4vQMT17zJovxgcdVuO_7mn9turjaKAJy3gC9hVYwmAPYAyWMpsdrysb9InNM-_GPGwO1dLoGL1_gEzgFcjaSdE3rmrHJz124FjXSMe6mgOfkqugQ9MzrQNGbbhs_MV1cbwF5fOmeT4UkEBX29Kgj-tVSrkV1Eybam98q-rH856p4orNB1vST7ns",
        "active": 1,
        "created_date": datetime.now(timezone.utc),
    }

    session.execute(
        text(
            """
            INSERT INTO token (id, user_id, jwt, active, created_date)
            VALUES (:id, :user_id, :jwt, :active, :created_date)
            """
        ),
        token_data,
    )
    session.commit()

    return token_data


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


def test_create_user(client):
    # arrange
    name = "foobar"
    email = "foobar@gmail.com"
    password = "1234"
    tier = 1
    # act
    # request
    response = client.post(
        "/users/",
        json={"name": name, "email": email, "password": password},
    )
    id = response.json()["user"]["id"]
    # assert
    assert response.status_code == 201
    # response
    assert response.json() == {
        "user": {"id": id, "name": name, "email": email, "tier": tier}
    }


def test_get_different_hash_with_same_input():
    # arrange
    plain = "1234"

    # act
    hash1 = Password.get_password_hash(plain)
    hash2 = Password.get_password_hash(plain)

    # assert
    assert hash1 != hash2
    assert Password.verify_password(plain, hash1) is True
    assert Password.verify_password(plain, hash2) is True


def test_empty_password_return_True():
    # arrange
    plain = ""
    hashed = Password.get_password_hash(plain)

    # act
    result = Password.verify_password(plain, hashed)

    # assert
    assert result is True


def test_delete_user_success_simple(client, session):
    # arrange:
    create = client.post(
        "/users/",
        json={"name": "James", "email": "1@gmail.com", "password": "1234"},
    )
    assert create.status_code == 201
    user_id = create.json()["user"]["id"]

    jwt_value = "test.jwt"
    session.execute(
        text(
            "INSERT INTO token (id, user_id, jwt, active, created_date) "
            "VALUES (:id, :user_id, :jwt, :active, :created_date)"
        ),
        {
            "id": str(uuid4()),
            "user_id": user_id,
            "jwt": jwt_value,
            "active": 1,
            "created_date": datetime.now(timezone.utc),
        },
    )
    session.commit()
    # act
    request = client.request("DELETE", f"/v2/users/{user_id}", json={"jwt": jwt_value})

    # assert
    assert request.status_code == 200
