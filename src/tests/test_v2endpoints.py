# import sys
# import os

# sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# import pytest
# from fastapi.testclient import TestClient
# from sqlalchemy.orm import Session
# from sqlalchemy import create_engine, text
# from uuid import uuid4

# from src.user_service.models.user import Base, UserRepository, get_user_repository
# from src.user_service.api import app


# # fixtures made by teacher


# @pytest.fixture(scope="function")
# def engine():
#     engine = create_engine("sqlite:///:memory:?check_same_thread=False")
#     Base.metadata.create_all(bind=engine)
#     yield engine


# @pytest.fixture(scope="function")
# def session(engine):
#     conn = engine.connect()
#     conn.begin()
#     db = Session(bind=conn)
#     yield db
#     db.rollback()
#     conn.close()


# @pytest.fixture(scope="function")
# def repo(session):
#     yield UserRepository(session)


# @pytest.fixture(scope="function")
# def client(repo):
#     app.dependency_overrides[get_user_repository] = lambda: repo
#     with TestClient(app) as c:
#         yield c


# @pytest.fixture(scope="function")
# def created_user(session):
#     """Creates a single user in the test DB."""
#     user_data = {
#         "id": str(uuid4()),
#         "name": "foo",
#         "email": "foo@gmail.com",
#         "tier": 1,  # needed to not crash, so its not null
#     }
#     session.execute(
#         text(
#             """
#             INSERT INTO users (id, name, email, password, tier)
#             VALUES (:id, :name, :email, '1234', :tier)
#             """
#         ),
#         user_data,
#     )
#     session.commit()
#     return user_data


# # -----------------------
# #     Tests for V2 endpoints
# # -----------------------

# # list all the users


# def test_list_users_v2_empty(client):
#     """return that its an empty list if they dont exist"""

#     response = client.get("/v2/users/")
#     assert response.status_code == 200
#     assert response.json() == {"users": []}


# def test_list_users_v2_with_users(client, session):
#     """thist tests lists out all the users"""

#     user_data = {
#         "id": str(uuid4()),
#         "name": "Alice",
#         "email": "alice@example.com",
#         "password": "1234",
#         "tier": 1,  # made this tier 1 instead of basic otherwise it crashes
#     }
#     session.execute(
#         text(
#             """
#             INSERT INTO users (id, name, email, password, tier)
#             VALUES (:id, :name, :email, :password, :tier)
#             """
#         ),
#         user_data,
#     )
#     session.commit()

#     response = client.get("/v2/users/")
#     data = response.json()["users"]

#     assert response.status_code == 200
#     assert len(data) == 1
#     assert data[0]["name"] == "Alice"


# # get by id, failign a bunch so doubke check


# def test_get_user_by_id_v2_found(client, created_user):
#     """this will get by Id and then return the users associated"""
#     uid = created_user["id"]
#     response = client.get(f"/v2/users/{uid}")

#     assert response.status_code == 200
#     data = response.json()["user"]

#     assert data["id"] == uid
#     assert data["name"] == created_user["name"]


# def test_get_user_by_id_v2_not_found(client):
#     """missing user so it should return an error message"""

#     response = client.get(f"/v2/users/{uuid4()}")
#     assert response.status_code == 200
#     assert response.json() == {"detail": "User not found"}


# # 2 get by name tests


# def test_get_user_by_name_v2_found(client, created_user):
#     """find the user ny the username"""

#     name = created_user["name"]
#     response = client.get(f"/v2/users/by-name/{name}")

#     assert response.status_code == 200
#     data = response.json()["user"]

#     assert data["name"] == name
#     assert "password" not in data


# def test_get_user_by_name_v2_not_found(client):
#     """should be not found, since the user doesnt exist"""

#     response = client.get("/v2/users/by-name/doesnotexist")
#     assert response.json() == {"detail": "User not found"}


# # 2 creating user tests


# def test_create_user_v2_success(client):
#     """create a new user and it is a success"""
#     payload = {"name": "Bob", "email": "bob@example.com", "password": "secret"}
#     resp = client.post("/v2/users/", json=payload)

#     assert resp.status_code == 201
#     data = resp.json()["user"]

#     assert data["name"] == "Bob"
#     assert "password" not in data


# def test_create_user_v2_conflict(client):
#     """doesnt allow dupkicate users"""
#     payload = {"name": "Bob", "email": "bob@example.com", "password": "secret"}
#     client.post("/v2/users/", json=payload)
#     resp2 = client.post("/v2/users/", json=payload)

#     assert resp2.status_code == 409
#     assert resp2.json() == {"detail": "User already exists"}


# # updating user test


# def test_update_user_v2_not_found(client):
#     """we are trying to update nonexistent user
#     this will return 404"""
#     uid = str(uuid4())
#     headers = {"Authorization": f"Bearer {uid}"}
#     resp = client.put(f"/v2/users/{uid}", json={"name": "noone"}, headers=headers)
#     assert resp.status_code == 404
#     assert resp.json() == {"detail": "User not found"}


# # changing password test


# def test_change_password_v2_success(client, created_user):
#     """we can change the password when authentication is good"""
#     uid = created_user["id"]
#     payload = {"password": "1234", "new_password": "5678"}
#     headers = {"Authorization": f"Bearer {uid}"}
#     resp = client.post(
#         f"/v2/users/{uid}/change-password", json=payload, headers=headers
#     )
#     assert resp.status_code == 200
#     assert resp.json() == {"detail": "Password updated successfully"}


# def test_change_password_v2_incorrect(client, created_user):
#     """wrong password so cant chnange"""
#     uid = created_user["id"]
#     payload = {"password": "wrongpw", "new_password": "whatever"}
#     headers = {"Authorization": f"Bearer {uid}"}
#     resp = client.post(
#         f"/v2/users/{uid}/change-password", json=payload, headers=headers
#     )
#     assert resp.status_code in [200, 401]
#     assert "Incorrect" in resp.json()["detail"]


# # deleteing user tests


# def test_delete_user_v2_success(client, created_user):
#     """Delete existing user by ID"""

#     uid = created_user["id"]
#     headers = {"Authorization": f"Bearer {uid}"}
#     resp = client.delete(f"/v2/users/{uid}", headers=headers)
#     assert resp.status_code == 200
#     assert "deleted successfully" in resp.json()["detail"]


# def test_delete_user_v2_not_found(client):
#     """Return not found for invalid user ID."""
#     uid = str(uuid4())
#     headers = {"Authorization": f"Bearer {uid}"}
#     resp = client.delete(f"/v2/users/{uid}", headers=headers)
#     assert resp.status_code in [200, 404]
#     assert "not found" in resp.json()["detail"]
