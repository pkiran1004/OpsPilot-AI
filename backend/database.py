import os
from pathlib import Path

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.config import DATABASE_PATH


class Base(DeclarativeBase):
    pass


DATABASE_URL = os.getenv(
    "OPSPILOT_DATABASE_URL", ""
).strip()

if not DATABASE_URL:
    database_path = Path(DATABASE_PATH).resolve()
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    DATABASE_URL = f"sqlite:///{database_path.as_posix()}"


options = {
    "pool_pre_ping": True
}

if DATABASE_URL.startswith("sqlite"):
    options["connect_args"] = {
        "check_same_thread": False
    }
else:
    options["pool_size"] = 5
    options["max_overflow"] = 10


engine = create_engine(
    DATABASE_URL,
    **options
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def init_db():
    from backend import models  # noqa: F401 - register ORM models in Base.metadata

    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(bind=engine)
        return

    existing = set(
        inspect(engine).get_table_names()
    )

    required = set(Base.metadata.tables)

    missing = required - existing

    if missing:
        raise RuntimeError(
            f"Database migrations required: {sorted(missing)}"
        )