from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, schemas


class PermitCRUD:
    @staticmethod
    def create(db: Session, payload: schemas.PermitCreate) -> models.WorkPermit:
        permit = models.WorkPermit(
            permit_no=payload.permit_no,
            team_id=payload.team_id,
            work_site=payload.work_site,
            risk_level=payload.risk_level.value,
            status=schemas.PermitStatus.DRAFT.value,
        )
        db.add(permit)
        db.commit()
        db.refresh(permit)
        return permit

    @staticmethod
    def get(db: Session, permit_id: int) -> models.WorkPermit | None:
        return db.get(models.WorkPermit, permit_id)

    @staticmethod
    def update_permit_no(db: Session, permit: models.WorkPermit, permit_no: str) -> models.WorkPermit:
        permit.permit_no = permit_no
        db.commit()
        db.refresh(permit)
        return permit

    @staticmethod
    def start(db: Session, permit: models.WorkPermit) -> models.WorkPermit:
        permit.status = schemas.PermitStatus.IN_PROGRESS.value
        permit.start_time = datetime.utcnow()
        db.commit()
        db.refresh(permit)
        return permit

    @staticmethod
    def finish(db: Session, permit: models.WorkPermit) -> models.WorkPermit:
        permit.status = schemas.PermitStatus.WAITING_REVIEW.value
        permit.end_time = datetime.utcnow()
        db.commit()
        db.refresh(permit)
        return permit

    @staticmethod
    def confirm(db: Session, permit: models.WorkPermit) -> models.WorkPermit:
        permit.status = schemas.PermitStatus.CLOSED.value
        permit.closed_time = datetime.utcnow()
        db.commit()
        db.refresh(permit)
        return permit

    @staticmethod
    def summary(db: Session, start_at: datetime | None, end_at: datetime | None) -> schemas.SummaryResponse:
        stmt = select(models.WorkPermit)
        if start_at is not None:
            stmt = stmt.where(models.WorkPermit.created_at >= start_at)
        if end_at is not None:
            stmt = stmt.where(models.WorkPermit.created_at <= end_at)
        permits = db.execute(stmt).scalars().all()
        total = len(permits)
        closed = len([p for p in permits if p.status == schemas.PermitStatus.CLOSED.value])
        in_progress = len([p for p in permits if p.status == schemas.PermitStatus.IN_PROGRESS.value])
        abnormal = len([p for p in permits if p.status == schemas.PermitStatus.ABNORMAL.value])
        return schemas.SummaryResponse(
            total_permits=total,
            closed_permits=closed,
            in_progress_permits=in_progress,
            abnormal_permits=abnormal,
        )

    @staticmethod
    def list_permits(
        db: Session,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        team_id: int | None = None,
        status: str | None = None,
    ) -> list[models.WorkPermit]:
        stmt = select(models.WorkPermit)
        if start_at is not None:
            stmt = stmt.where(models.WorkPermit.start_time >= start_at)
        if end_at is not None:
            stmt = stmt.where(models.WorkPermit.start_time <= end_at)
        if team_id is not None:
            stmt = stmt.where(models.WorkPermit.team_id == team_id)
        if status is not None:
            stmt = stmt.where(models.WorkPermit.status == status)
        stmt = stmt.order_by(models.WorkPermit.start_time.desc())
        return db.execute(stmt).scalars().all()
