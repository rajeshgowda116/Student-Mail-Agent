from sqlalchemy.orm import Session

from app import models, schemas


def create_task(db: Session, task: schemas.TaskCreate) -> models.Task:
    db_task = models.Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def get_all_tasks(db: Session) -> list[models.Task]:
    return db.query(models.Task).order_by(models.Task.created_at.desc()).all()


def get_task_by_id(db: Session, task_id: int) -> models.Task | None:
    return db.query(models.Task).filter(models.Task.id == task_id).first()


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
