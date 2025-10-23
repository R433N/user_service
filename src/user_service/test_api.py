import pytest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, text
from .models.user import Base, UserRepository, get_user_repository
from uuid import uuid4
from authlib.jose import jwt

from .api import app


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


def test_read_user(client, created_user):
    # arrange
    uid = created_user["id"]
    # act
    response = client.get(f"/users/{uid}")
    # assert
    assert response.status_code == 200
    expected_user = {
        "id": created_user["id"],
        "name": created_user["name"],
        "email": created_user["email"],
        "tier": created_user["tier"],
    }
    assert response.json() == {"user": expected_user}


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


def test_create_existing_user(client):
    # arrange
    name = "foobar"
    email = "foobar@gmail.com"
    password = "1234"
    # act
    client.post("/users/", json={"name": name, "email": email, "password": password})
    second_response = client.post(
        "/users/", json={"name": name, "email": email, "password": password}
    )
    # assert
    assert second_response.status_code == 409
    assert second_response.json() == {"detail": "Item already exists"}


# def test_exisiting_user(client):
#     # arrange
#     name = "James"
#     password = "1234"
#     expiry = "2025-10-17 8:31:31"
#     # act
#     response = client.post(
#         "/v2/authentications/",
#         json={"name": name, "password": password, "expiry": expiry},
#     )
#     # assert
#     assert response.status_code == 201


def test_verify_user():
    # arrange
    name = "James"
    password = "1234"
    expiry = "2025-10-17 8:31:31"
    expectedResult = True
    self = UserRepository
    # act
    actualResult = UserRepository.verify_user_by_name_and_password(self, name, password)
    return expectedResult == actualResult


def test_unverified_user():
    # arrange
    name = "Jamffffffffes"
    password = "1234"
    expiry = "2025-10-17 8:31:31"
    expectedResult = False
    self = UserRepository
    # act
    actualResult = UserRepository.verify_user_by_name_and_password(self, name, password)
    return expectedResult == actualResult
