import pytest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, text
from user_service.password import Password
from .models.user import Base, User, UserOut, UserRepository, get_user_repository
import uuid
from uuid import uuid4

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
        "password": Password.get_password_hash("123"),
    }
    session.execute(
        text(
            "INSERT INTO users (id, name, email, password) VALUES (:id, :name, :email, :password)"
        ),
        user_data,
    )
    session.commit()
    return user_data


@pytest.fixture(scope="function")
def created_user(session):
    user_data = {
        "id": str(uuid4()),
        "name": "foo",
        "email": "foo@gmail.com",
    }
    session.execute(
        text(
            "INSERT INTO users (id, name, email, password) VALUES (:id, :name, :email, '1234')"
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
    assert response.json() == {"user": created_user}


def test_create_user(client):
    # arrange
    name = "foobar"
    email = "foobar@gmail.com"
    password = "1234"
    # act
    response = client.post(
        "/users/", json={f"name": name, "email": email, "password": password}
    )
    id = response.json()["user"]["id"]
    # assert
    assert response.status_code == 201
    assert response.json() == {"user": {"id": id, "name": name, "email": email}}


def test_create_existing_user(client, created_user):
    # arrange
    name = "foobar"
    email = "foobar@gmail.com"
    password = "1234"
    # act
    first_response = client.post(
        "/users/", json={f"name": name, "email": email, "password": password}
    )
    second_response = client.post(
        "/users/", json={f"name": name, "email": email, "password": password}
    )
    # assert
    assert second_response.status_code == 409
    assert second_response.json() == {"detail": "Item already exists"}
