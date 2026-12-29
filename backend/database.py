from sqlalchemy import create_engine, URL
from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker
)

from backend.config import DATABASE_PATH


class Base(DeclarativeBase):
    pass


database_url = URL.create(
    "sqlite",
    database=str(DATABASE_PATH)
)

engine = create_engine(
    database_url,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def init_db():
    from backend import models

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    Base.metadata.create_all(bind=engine)