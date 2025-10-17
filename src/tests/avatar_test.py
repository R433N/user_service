import io
from fastapi.testclient import TestClient
from user_service.api import app
from PIL import Image

client = TestClient(app)

def test_create_user_without_avatar():
    response = client.post("/users/", json={
        "name": "Rohit_Test",
        "email": "rohit@test.com",
        "password": "1234"
    })
    assert response.status_code == 201
    
    user_id = response.json()["user"]["id"]
    
    avatar_response = client.get(f"/users/{user_id}/avatar")
    assert avatar_response.status_code == 404


def test_upload_and_get_avatar():
    response = client.post("/users/", json={
        "name": "Jane_Test",
        "email": "jane@test.com",
        "password": "abcd"
    })
    assert response.status_code == 201
    
    user_id = response.json()["user"]["id"]
    
    img = Image.new('RGB', (1, 1), color='red')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    files = {"file": ("avatar.png", img_bytes, "image/png")}
    upload_response = client.post(f"/users/{user_id}/avatar", files=files)
    assert upload_response.status_code == 200
    assert upload_response.json()["detail"] == f"Avatar uploaded for user {user_id}"
    
    avatar_response = client.get(f"/users/{user_id}/avatar")
    assert avatar_response.status_code == 200
    assert avatar_response.headers["content-type"] == "image/png"
    
    retrieved_img = Image.open(io.BytesIO(avatar_response.content))
    assert retrieved_img.size == (80, 80)


def test_avatar_is_resized():
    response = client.post("/users/", json={
        "name": "Alice_Test",
        "email": "alice@test.com",
        "password": "secure_pass"
    })
    user_id = response.json()["user"]["id"]
    
    large_img = Image.new('RGB', (500, 500), color='blue')
    img_bytes = io.BytesIO()
    large_img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    files = {"file": ("large_avatar.png", img_bytes, "image/png")}
    upload_response = client.post(f"/users/{user_id}/avatar", files=files)
    assert upload_response.status_code == 200
    
    avatar_response = client.get(f"/users/{user_id}/avatar")
    retrieved_img = Image.open(io.BytesIO(avatar_response.content))
    assert retrieved_img.size == (80, 80), "Image should be resized to 80x80"    
