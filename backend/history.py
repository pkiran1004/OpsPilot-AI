from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import DiagnosticRecord


def save_diagnostic(db: Session, report: dict):

    record = DiagnosticRecord(
        created_at=report["timestamp"],
        overall_health=report[
            "health_analysis"
        ]["overall_health"],
        report=report
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

        return record

    except Exception:
        db.rollback()
        raise


def get_history(db: Session, limit=20, offset=0):

    statement = (
        select(DiagnosticRecord)
        .order_by(DiagnosticRecord.id.desc())
        .limit(limit)
        .offset(offset)
    )

    return db.scalars(statement).all()


def get_record(db: Session, record_id: int):

    return db.get(DiagnosticRecord, record_id)


def serialize_record(record, include_report=False):

    result = {
        "id": record.id,
        "created_at": record.created_at,
        "overall_health": record.overall_health
    }

    if include_report:
        result["report"] = record.report

    return result