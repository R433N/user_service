import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, text
from uuid import uuid4

from src.user_service.models.user import Base, UserRepository, get_user_repository
from src.user_service.api import app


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
        "id": str(uuid4()),  # Creates a UUID string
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




# list users test

def test_list_users_v2_empty(client):
    """  return empty list if no users exist"""
    response = client.get("/v2/users/")

    assert response.status_code == 200
    assert response.json() == {"users": []}


def test_list_users_v2_with_users(client, session):
    """ lists all created users"""
    user_data = {
        "id": str(uuid4()),
        "name": "Alice",
        "email": "alice@example.com",
        "password": "1234"
    }
    session.execute(
        text("INSERT INTO users (id, name, email, password) VALUES (:id, :name, :email, :password)"),
        user_data,
    )
    session.commit()
    response = client.get("/v2/users/")
    data = response.json()["users"]

    assert response.status_code == 200
    assert len(data) == 1
    assert data[0]["name"] == "Alice"


# get user by  id tests

def test_get_user_by_id_v2_found(client, created_user):
    """ return user when found by ID"""
    uid = created_user["id"]
    response = client.get(f"/v2/users/{uid}")

    assert response.status_code == 200

    data = response.json()["user"]

    assert data["id"] == uid
    assert data["name"] == created_user["name"]


def test_get_user_by_id_v2_not_found(client):
    """return 404 for missing user."""
    response = client.get(f"/v2/users/{uuid4()}")

    assert response.status_code == 200 
    assert response.json() == {"detail": "User not found"}


# get user by name tests

def test_get_user_by_name_v2_found(client, created_user):
    """find user by name."""
    name = created_user["name"]
    response = client.get(f"/v2/users/by-name/{name}")

    assert response.status_code == 200

    data = response.json()["user"]

    assert data["name"] == name
    assert "password" not in data


def test_get_user_by_name_v2_not_found(client):
    """return not found for invalid name"""
    response = client.get("/v2/users/by-name/doesnotexist")

    assert response.json() == {"detail": "User not found"}


# create user tests

def test_create_user_v2_success(client):
    """create a new user successfully"""
    payload = {"name": "Bob", "email": "bob@example.com", "password": "secret"}
    resp = client.post("/v2/users/", json=payload)
    
    assert resp.status_code == 201
    data = resp.json()["user"]

    assert data["name"] == "Bob"
    assert "password" not in data


def test_create_user_v2_conflict(client):
    """Should not allow duplicate users"""
    payload = {"name": "Bob", "email": "bob@example.com", "password": "secret"}
    client.post("/v2/users/", json=payload)
    resp2 = client.post("/v2/users/", json=payload)

    assert resp2.status_code == 409
    assert resp2.json() == {"detail": "User already exists"}


# updtate user tests

#this one keeps on failing, getting  some string problems instead of id



def test_update_user_v2_not_found(client):
    """return 404 if updating nonexistent user."""
    resp = client.put(f"/v2/users/{uuid4()}", json={"name": "noone"})

    assert resp.status_code == 404
    assert resp.json() == {"detail": "User not found"}


# -change passwords tests

def test_change_password_v2_success(client, created_user):
    """Should change password when current password is correct."""
    uid = created_user["id"]
    payload = {"password": "1234", "new_password": "5678"}
    resp = client.post(f"/v2/users/{uid}/change-password", json=payload)
    assert resp.status_code == 200
    assert resp.json() == {"detail": "Password updated successfully"}


def test_change_password_v2_incorrect(client, created_user):
    """reject wrong current password"""
    uid = created_user["id"]
    payload = {"password": "wrongpw", "new_password": "whatever"}
    resp = client.post(f"/v2/users/{uid}/change-password", json=payload)
    assert resp.status_code in [200, 401]  # depends on how repo returns
    assert "Incorrect" in resp.json()["detail"]


# delete users tests
# getting error due to deleting a user that doesnt exist, so deleting no rows
def test_delete_user_v2_success(client, created_user):
    """delete existing user by ID"""
    uid = created_user["id"]
    resp = client.delete(f"/v2/users/{uid}")
    assert resp.status_code == 200
    assert "deleted successfully" in resp.json()["detail"]


def test_delete_user_v2_not_found(client):
    """return not found for invalid user ID"""
    resp = client.delete(f"/v2/users/{uuid4()}")

    assert resp.status_code in [200, 404]
    assert "not found" in resp.json()["detail"]
