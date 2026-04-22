from datetime import datetime

from sqlalchemy import DateTime, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class WorkPermit(Base):
    __tablename__ = "work_permit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    permit_no: Mapped[str | None] = mapped_column(String(64), nullable=True)
    team_id: Mapped[int] = mapped_column(Integer, nullable=False)
    work_site: Mapped[str] = mapped_column(String(255), nullable=False)
    risk_level: Mapped[str] = mapped_column(
        Enum("LOW", "MEDIUM", "HIGH", name="risk_level_enum"), default="LOW", nullable=False
    )
    status: Mapped[str] = mapped_column(
        Enum(
            "DRAFT",
            "IN_PROGRESS",
            "WAITING_REVIEW",
            "REVIEWED",
            "CLOSED",
            "ABNORMAL",
            name="permit_status_enum",
        ),
        default="DRAFT",
        nullable=False,
    )
    start_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
