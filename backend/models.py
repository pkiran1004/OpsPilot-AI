from sqlalchemy import String, Integer, JSON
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