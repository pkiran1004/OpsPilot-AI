from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)

from sqlalchemy.orm import Session

from backend.database import get_db

from backend.models import User

from backend.auth import (
    get_current_user,
    operator_required
)

from backend.ai_engine import ask_assistant

from backend.incident_service import (
    classify_severity,
    create_incident,
    get_incident,
    list_incidents,
    change_status,
    serialize_incident,
    get_timeline,
    generate_rca
)


router = APIRouter(
    prefix="/api/v1/incidents",
    tags=["Incident Management"],
    dependencies=[Depends(get_current_user)]
)


class ManualIncidentRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    title: str = Field(
        min_length=5,
        max_length=200
    )

    description: str = Field(
        min_length=10,
        max_length=2000
    )

    severity: Literal[
        "LOW",
        "MEDIUM",
        "HIGH",
        "CRITICAL"
    ] = "MEDIUM"


class DiagnosticIncidentRequest(BaseModel):

    source: Literal[
        "system",
        "kubernetes"
    ]


class StatusUpdateRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    status: Literal[
        "INVESTIGATING",
        "RESOLVED",
        "CLOSED"
    ]

    note: str = Field(
        min_length=3,
        max_length=1000
    )

    root_cause: str | None = Field(
        default=None,
        max_length=2000
    )

    resolution_summary: str | None = Field(
        default=None,
        max_length=2000
    )


@router.post("/", status_code=201)
def register_incident(

    request: ManualIncidentRequest,

    db: Session = Depends(get_db),

    user: User = Depends(operator_required)
):

    incident = create_incident(

        db=db,

        title=request.title,

        description=request.description,

        source="manual",

        severity=request.severity,

        actor=user.username
    )

    return serialize_incident(
        incident,
        include_details=True
    )


@router.post(
    "/from-diagnostics",
    status_code=201
)
def register_diagnostic_incident(

    request: DiagnosticIncidentRequest,

    db: Session = Depends(get_db),

    user: User = Depends(operator_required)
):

    report = ask_assistant(
        f"Investigate {request.source} health",
        request.source
    )

    severity = classify_severity(
        report["status"]
    )

    if severity is None:

        raise HTTPException(
            status_code=409,
            detail="No actionable warning or critical finding"
        )

    incident = create_incident(

        db=db,

        title=(
            f"{request.source.title()} diagnostic alert"
        ),

        description=(
            "Infrastructure diagnostics detected "
            f'{report["status"]} conditions. '
            "Operator investigation required."
        ),

        source=request.source,

        severity=severity,

        actor=user.username,

        evidence={
            "collected_at": report["timestamp"],

            "health_status": report["status"],

            "assessment_complete":
                report["assessment_complete"],

            "observations":
                report["observations"][:30],

            "observations_truncated":
                len(report["observations"]) > 30
        }
    )

    return serialize_incident(
        incident,
        include_details=True
    )


@router.get("/")
def incident_list(

    limit: int = Query(20, ge=1, le=100),

    offset: int = Query(0, ge=0),

    status: Literal[
        "OPEN",
        "INVESTIGATING",
        "RESOLVED",
        "CLOSED"
    ] | None = None,

    db: Session = Depends(get_db)
):

    incidents = list_incidents(
        db,
        limit,
        offset,
        status
    )

    return [

        serialize_incident(incident)

        for incident in incidents
    ]


@router.get("/{incident_id}")
def incident_details(

    incident_id: int,

    db: Session = Depends(get_db)
):

    incident = get_incident(
        db,
        incident_id
    )

    return serialize_incident(
        incident,
        include_details=True
    )


@router.patch("/{incident_id}/status")
def update_incident_status(

    incident_id: int,

    request: StatusUpdateRequest,

    db: Session = Depends(get_db),

    user: User = Depends(operator_required)
):

    incident = get_incident(
        db,
        incident_id
    )

    incident = change_status(

        db=db,

        incident=incident,

        new_status=request.status,

        actor=user.username,

        note=request.note,

        root_cause=request.root_cause,

        resolution_summary=
            request.resolution_summary
    )

    return serialize_incident(
        incident,
        include_details=True
    )


@router.get("/{incident_id}/timeline")
def incident_timeline(

    incident_id: int,

    db: Session = Depends(get_db)
):

    get_incident(
        db,
        incident_id
    )

    return get_timeline(
        db,
        incident_id
    )


@router.get("/{incident_id}/rca")
def incident_rca(

    incident_id: int,

    db: Session = Depends(get_db)
):

    incident = get_incident(
        db,
        incident_id
    )

    return generate_rca(
        db,
        incident
    )