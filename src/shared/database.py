from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import os

engine = None


def get_db():
    global engine
    if not engine:
        host = os.environ["DATABASE_HOST"]
        username = os.environ["DATABASE_USER"]
        password = os.environ["DATABASE_PASSWORD"]
        database = os.environ["DATABASE_NAME"]

        DATABASE_URL = "postgresql://postgres_user:LqQFSXPHcTySl1KZTuhAPw8OjN7cqQiS@dpg-d4l61cuuk2gs73873qb0-a.oregon-postgres.render.com/users_0txa"

        engine = create_engine(DATABASE_URL)

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
