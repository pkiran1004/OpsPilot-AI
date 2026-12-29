import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.database import Base
from backend.history import (
    save_diagnostic,
    get_history,
    get_record
)


@pytest.fixture
def db():

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


@pytest.fixture
def sample_report():

    return {
        "timestamp": "2026-12-24T10:00:00+00:00",
        "health_analysis": {
            "overall_health": "NORMAL"
        }
    }


def test_save_diagnostic(db, sample_report):

    record = save_diagnostic(db, sample_report)

    assert record.id is not None
    assert record.overall_health == "NORMAL"


def test_get_history(db, sample_report):

    save_diagnostic(db, sample_report)

    records = get_history(db)

    assert len(records) == 1


def test_get_record(db, sample_report):

    saved = save_diagnostic(db, sample_report)

    record = get_record(db, saved.id)

    assert record.id == saved.id
    assert record.report == sample_report


def test_missing_record(db):

    assert get_record(db, 999) is None