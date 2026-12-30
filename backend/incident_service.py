from datetime import datetime, timezone

from fastapi import HTTPException

from sqlalchemy import select, update

from backend.models import (
    Incident,
    IncidentEvent
)


TRANSITIONS = {
    "OPEN": {"INVESTIGATING"},
    "INVESTIGATING": {"RESOLVED"},
    "RESOLVED": {"CLOSED"},
    "CLOSED": set()
}


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


def classify_severity(health_status):

    mapping = {
        "CRITICAL": "HIGH",
        "WARNING": "MEDIUM"
    }

    return mapping.get(health_status)


def add_event(
    db,
    incident_id,
    actor,
    action,
    message,
    details=None
):

    event = IncidentEvent(

        incident_id=incident_id,

        actor=actor,

        action=action,

        message=message,

        timestamp=utc_now(),

        details=details or {}
    )

    db.add(event)


def create_incident(
    db,
    title,
    description,
    source,
    severity,
    actor,
    evidence=None
):

    timestamp = utc_now()

    incident = Incident(

        title=title,

        description=description,

        source=source,

        severity=severity,

        status="OPEN",

        created_by=actor,

        created_at=timestamp,

        updated_at=timestamp,

        evidence=evidence or {}
    )

    try:

        db.add(incident)

        db.flush()

        add_event(
            db,
            incident.id,
            actor,
            "CREATED",
            "Incident registered",
            {
                "severity": severity,
                "source": source,
                "status": "OPEN"
            }
        )

        db.commit()

        db.refresh(incident)

        return incident

    except Exception:

        db.rollback()

        raise


def get_incident(db, incident_id):

    incident = db.get(
        Incident,
        incident_id
    )

    if incident is None:

        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return incident


def list_incidents(
    db,
    limit=20,
    offset=0,
    status=None
):

    statement = select(Incident)

    if status:

        statement = statement.where(
            Incident.status == status
        )

    statement = (

        statement
        .order_by(Incident.id.desc())
        .limit(limit)
        .offset(offset)
    )

    return db.scalars(
        statement
    ).all()


def change_status(
    db,
    incident,
    new_status,
    actor,
    note,
    root_cause=None,
    resolution_summary=None
):

    previous_status = incident.status

    allowed = TRANSITIONS.get(
        previous_status,
        set()
    )

    if new_status not in allowed:

        raise HTTPException(
            status_code=409,
            detail="Invalid incident status transition"
        )

    timestamp = utc_now()

    values = {
        "status": new_status,
        "updated_at": timestamp
    }

    if new_status == "RESOLVED":

        if (
            not root_cause
            or not root_cause.strip()
            or not resolution_summary
            or not resolution_summary.strip()
        ):

            raise HTTPException(
                status_code=422,
                detail=(
                    "Root cause assessment and "
                    "resolution summary are required"
                )
            )

        values.update({
            "root_cause": root_cause.strip(),

            "resolution_summary":
                resolution_summary.strip(),

            "resolved_at": timestamp
        })

    try:

        result = db.execute(

            update(Incident)

            .where(
                Incident.id == incident.id,
                Incident.status == previous_status
            )

            .values(**values)

            .execution_options(
                synchronize_session=False
            )
        )

        if result.rowcount != 1:

            raise HTTPException(
                status_code=409,
                detail="Incident status has changed. Refresh and retry."
            )

        add_event(
            db,
            incident.id,
            actor,
            "STATUS_CHANGED",
            note,
            {
                "from": previous_status,
                "to": new_status
            }
        )

        db.commit()

        db.refresh(incident)

        return incident

    except Exception:

        db.rollback()

        raise


def serialize_incident(
    incident,
    include_details=False
):

    result = {
        "id": incident.id,

        "incident_number":
            f"INC-{incident.id:06d}",

        "title": incident.title,

        "source": incident.source,

        "severity": incident.severity,

        "status": incident.status,

        "created_by": incident.created_by,

        "created_at": incident.created_at,

        "updated_at": incident.updated_at,

        "resolved_at": incident.resolved_at
    }

    if include_details:

        result.update({
            "description": incident.description,

            "root_cause": incident.root_cause,

            "resolution_summary":
                incident.resolution_summary,

            "evidence": incident.evidence
        })

    return result


def get_timeline(db, incident_id):

    statement = (

        select(IncidentEvent)

        .where(
            IncidentEvent.incident_id == incident_id
        )

        .order_by(
            IncidentEvent.id.asc()
        )
    )

    events = db.scalars(
        statement
    ).all()

    return [

        {
            "id": event.id,

            "actor": event.actor,

            "action": event.action,

            "message": event.message,

            "timestamp": event.timestamp,

            "details": event.details
        }

        for event in events
    ]


def generate_rca(db, incident):

    resolution_seconds = None

    if incident.resolved_at:

        created = datetime.fromisoformat(
            incident.created_at
        )

        resolved = datetime.fromisoformat(
            incident.resolved_at
        )

        resolution_seconds = int(
            (resolved - created)
            .total_seconds()
        )

    return {
        "report_type": "Root Cause Analysis",

        "report_status": (
            "CLOSED_RECORD"
            if incident.status == "CLOSED"
            else "DRAFT"
        ),

        "generated_at": utc_now(),

        "incident": serialize_incident(
            incident,
            include_details=True
        ),

        "timeline": get_timeline(
            db,
            incident.id
        ),

        "record_to_resolution_seconds":
            resolution_seconds,

        "limitations": (
            "Root cause and resolution are entered "
            "by authorized operators. Incident creation "
            "time may differ from actual failure onset."
        )
    }