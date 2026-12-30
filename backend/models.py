from sqlalchemy import (
    String,
    Integer,
    JSON,
    Boolean,
    ForeignKey,
    Text
)
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base


class DiagnosticRecord(Base):

    __tablename__ = "diagnostic_history"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    overall_health: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    report: Mapped[dict] = mapped_column(
        JSON,
        nullable=False
    )


class User(Base):

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    username: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(20),
        default="viewer",
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )


class Incident(Base):

    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="OPEN",
        nullable=False
    )

    created_by: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    created_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    updated_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    resolved_at: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    root_cause: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    resolution_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    evidence: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )


class IncidentEvent(Base):

    __tablename__ = "incident_events"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    incident_id: Mapped[int] = mapped_column(
        ForeignKey("incidents.id"),
        nullable=False,
        index=True
    )

    actor: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    timestamp: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    details: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )