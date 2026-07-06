from sqlalchemy.orm import Session

from app import models, schemas
from app.services.priority_service import apply_priority, get_relevant_date, recalculate_task_priorities


def create_task(db: Session, task: schemas.TaskCreate) -> models.Task:
    db_task = models.Task(**task.model_dump())
    apply_priority(db_task)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def create_task_from_email(db: Session, task: schemas.TaskCreateFromEmail) -> models.Task:
    db_task = models.Task(**task.model_dump())
    apply_priority(db_task)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def get_all_tasks(db: Session) -> list[models.Task]:
    recalculate_task_priorities(db)
    tasks = db.query(models.Task).all()
    return sorted(tasks, key=_task_sort_key)


def _task_sort_key(task: models.Task):
    completed_rank = 1 if task.completed else 0
    relevant_date = get_relevant_date(task.due_date, task.event_date)
    no_date_rank = 1 if relevant_date is None else 0
    return (
        completed_rank,
        -int(task.priority_score or 0),
        no_date_rank,
        relevant_date or task.created_at,
        task.created_at,
    )


def get_task_by_id(db: Session, task_id: int) -> models.Task | None:
    return db.query(models.Task).filter(models.Task.id == task_id).first()


def get_task_by_source_email_id(db: Session, source_email_id: str) -> models.Task | None:
    return db.query(models.Task).filter(models.Task.source_email_id == source_email_id).first()


def update_task(
    db: Session,
    task_id: int,
    task_update: schemas.TaskUpdate,
) -> models.Task | None:
    db_task = get_task_by_id(db, task_id)
    if db_task is None:
        return None

    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_task, field, value)

    apply_priority(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def delete_task(db: Session, task_id: int) -> models.Task | None:
    db_task = get_task_by_id(db, task_id)
    if db_task is None:
        return None

    db.delete(db_task)
    db.commit()
    return db_task


def mark_task_completed(db: Session, task_id: int) -> models.Task | None:
    db_task = get_task_by_id(db, task_id)
    if db_task is None:
        return None

    db_task.completed = True
    db.commit()
    db.refresh(db_task)
    return db_task


def create_email_summary(
    db: Session,
    email_summary: schemas.EmailSummaryCreate,
) -> models.EmailSummary:
    db_summary = models.EmailSummary(**email_summary.model_dump())
    db.add(db_summary)
    db.commit()
    db.refresh(db_summary)
    return db_summary


def get_email_summary_by_source_email_id(
    db: Session,
    source_email_id: str,
) -> models.EmailSummary | None:
    return (
        db.query(models.EmailSummary)
        .filter(models.EmailSummary.source_email_id == source_email_id)
        .first()
    )


def get_all_email_summaries(db: Session) -> list[models.EmailSummary]:
    return db.query(models.EmailSummary).order_by(models.EmailSummary.created_at.desc()).all()


def delete_email_summary(db: Session, summary_id: int) -> models.EmailSummary | None:
    db_summary = db.query(models.EmailSummary).filter(models.EmailSummary.id == summary_id).first()
    if db_summary is None:
        return None
    db.delete(db_summary)
    db.commit()
    return db_summary


def get_app_settings(db: Session) -> models.AppSettings:
    settings = db.query(models.AppSettings).filter(models.AppSettings.id == 1).first()
    if settings is not None:
        return settings

    settings = models.AppSettings(id=1)
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return settings


def update_app_settings(
    db: Session,
    settings_update: schemas.AppSettingsUpdate,
) -> models.AppSettings:
    settings = get_app_settings(db)
    update_data = settings_update.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(settings, field, value)

    db.commit()
    db.refresh(settings)
    return settings
