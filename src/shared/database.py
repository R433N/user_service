from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import os

engine = None


def get_db():
    global engine
    if not engine:
        host = os.environ["POSTGRES_HOST"]
        username = os.environ["POSTGRES_USER"]
        password = os.environ["POSTGRES_PASSWORD"]
        database = os.environ["POSTGRES_NAME"]

        DATABASE_URL = (
            f"postgresql+psycopg2://{username}:{password}@{host}:5432/{database}"
        )

        engine = create_engine(DATABASE_URL)

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
