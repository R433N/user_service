import pytest
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import create_engine, text, select
from user_service.models.token import (
    TokenRepository,
    get_token_repository,
    Token,
    store,
)
from user_service.models.user import Base
from sqlalchemy.orm import Session
from user_service.api import app
from fastapi.testclient import TestClient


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
    yield TokenRepository(session)


@pytest.fixture(scope="function")
def client(repo):
    app.dependency_overrides[get_token_repository] = lambda: repo
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="function")
def token_repo(session):
    yield TokenRepository(session)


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


def test_no_jwt_allows_request_initially(client):
    # arrange
    store.clear()

    # act
    response = client.post(
        "/v2/use_token/",
        json={"jwt": ""},
    )

    assert response.status_code == 200


def test_deactivate_valid_token(token_repo, session, created_token):
    # arrange
    jwt_value = created_token["jwt"]

    # act
    token_repo.deactivate_token(jwt_value)

    # assert
    stmt = session.execute(
        select(Token.active).where(Token.jwt == jwt_value)
    ).scalar_one_or_none()
    assert stmt is not None
    assert stmt == 0


def test_deactivate_nonexistent_token(token_repo, session):
    # arrange
    jwt_value = ""

    # act
    token_repo.deactivate_token(jwt_value)

    # assert
    stmt = session.execute(
        select(Token.active).where(Token.jwt == jwt_value)
    ).scalar_one_or_none()
    assert stmt is None


def test_deactivate_already_inactive_token(token_repo, session):
    # arrange:
    jwt_value = f"inactive-{uuid4()}"
    session.execute(
        text(
            "INSERT INTO token (id, user_id, jwt, active, created_date) "
            "VALUES (:id, :user_id, :jwt, :active, :created_date)"
        ),
        {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "jwt": jwt_value,
            "active": 0,
            "created_date": datetime.now(timezone.utc),
        },
    )
    session.commit()

    # act
    token_repo.deactivate_token(jwt_value)

    # assert
    stmt = session.execute(
        select(Token.active).where(Token.jwt == jwt_value)
    ).scalar_one_or_none()
    assert stmt is not None
    assert stmt == 0


def test_is_deactivate_token_saved(token_repo, session, created_token):
    # arrange
    jwt_value = created_token["jwt"]

    # act
    token_repo.deactivate_token(jwt_value)

    # assert
    stmt = session.execute(
        select(Token.active).where(Token.jwt == jwt_value)
    ).scalar_one_or_none()
    assert stmt is not None
    assert stmt == 0


def test_use_ip_limit(token_repo):
    # arrange
    store.clear()
    ip = "1.2.3.4"
    jwt_value = ""

    # act
    result = token_repo.use_token(jwt_value, ip, False)

    # assert
    assert result is None


def test_too_many_ip_calls(token_repo):
    # arrange
    store.clear()
    ip = "1.2.3.4"
    jwt_value = ""

    # act
    first = token_repo.use_token(jwt_value, ip, False)
    second = token_repo.use_token(jwt_value, ip, False)

    # assert
    assert first is None
    assert second.status_code == 429


def test_inactive_token_allows_request(token_repo, session, created_user):
    # arrange
    store.clear()
    user_id = created_user["id"]
    jwt_value = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJiMzEwMmEzYi1iYjA5LTRlY2YtOGJmZS1mNjA5ZTdiY2ZkZjYiLCJleHAiOjE3NjE4NDY4MTUsInRpZXIiOjF9.yKqJVJFYakTMAuH6Qq3uIEVB_2jX2SQJGLK4QG0OpFBS3xVY-0pbzBLxbjzer-COm5v_fN2K83dbmfzJFOv6Vb6mzWD7WZT3wQYvp2p44JGYO-fSEwCfvSUgYkJfSgW9vFoV9xLj6eFLEewTkTe3LF0GJd4ItfYFuhKj-dgLFVIiL1Fd_bQvbR9IbCClzzswa0W0OHoM0ESY7a_5O5trsgi7iGEojgqlFnev7uignNpbDWClYEkfwBDtAiZHm-uDVFIX6z4cn4ccp5jwzRoAERfks9MNHErSq2Z1OvQ0NjNmMxGeqedWXbLGjchu9zEoyBlQgIE6bwplj_LptBuWGMtuR2sDRi4A4kVzBXc-FTU6IBowRaJbTV7tDVCY_y4nWRzFltJ9CAQJLTiucDIdb5I1Qhp_Dav7RhiBUK5K1BrDGwaCu58iNV2Tb4kk61jK3HE2RjWP3SCj2DBMZQMgY8MRpVxMpPqy-YvsGeCD40dN0d8CkIrj4vQMT17zJovxgcdVuO_7mn9turjaKAJy3gC9hVYwmAPYAyWMpsdrysb9InNM-_GPGwO1dLoGL1_gEzgFcjaSdE3rmrHJz124FjXSMe6mgOfkqugQ9MzrQNGbbhs_MV1cbwF5fOmeT4UkEBX29Kgj-tVSrkV1Eybam98q-rH856p4orNB1vST7ns"
    ip = "1.2.3.4"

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
    result = token_repo.use_token(jwt_value, ip, False)

    # assert
    assert result.status_code == 401


def test_use_inactive_token(token_repo, session, created_user):
    # arrange
    store.clear()
    user_id = created_user["id"]
    jwt_value = f"invalid-{uuid4()}"

    session.execute(
        text(
            "INSERT INTO token (id, user_id, jwt, active, created_date) "
            "VALUES (:id, :user_id, :jwt, :active, :created_date)"
        ),
        {
            "id": str(uuid4()),
            "user_id": user_id,
            "jwt": jwt_value,
            "active": 0,
            "created_date": datetime.now(timezone.utc),
        },
    )
    session.commit()

    # act
    first = token_repo.use_token(jwt_value, "1.2.3.4", False)
    second = token_repo.use_token(jwt_value, "1.2.3.4", False)

    # assert
    assert first is None
    assert hasattr(second, "status_code")
    assert second.status_code == 429


def test_different_ips(token_repo):
    # arrange
    store.clear()
    jwt_value = ""

    # act
    first_ip_first = token_repo.use_token(jwt_value, "1.2.3.4", False)
    first_ip_second = token_repo.use_token(jwt_value, "1.2.3.4", False)

    second_ip_first = token_repo.use_token(jwt_value, "1.1.1.1", False)
    second_ip_second = token_repo.use_token(jwt_value, "1.1.1.1", False)

    # assert
    assert first_ip_first is None
    assert first_ip_second.status_code == 429
    assert second_ip_first is None
    assert second_ip_second.status_code == 429


def test_rate_limite_after_many_calls(client):
    # arrange
    store.clear()

    # act
    r1 = client.post("/v2/use_token/", json={"jwt": ""})
    r2 = client.post("/v2/use_token/", json={"jwt": ""})

    # assert
    assert r1.status_code != 429
    assert r2.status_code == 429
