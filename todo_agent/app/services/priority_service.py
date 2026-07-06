from datetime import datetime

from sqlalchemy.orm import Session

from app import models


TASK_TYPE_WEIGHTS = {
    "exam": 10,
    "assignment": 8,
    "project": 8,
    "lab": 7,
    "placement": 7,
    "internship": 7,
    "presentation": 6,
    "fee": 6,
    "document": 6,
    "registration": 5,
    "form": 5,
    "meeting": 4,
    "seminar": 4,
    "homework": 4,
    "general": 2,
}


def calculate_priority_score(
    due_date: datetime | None,
    event_date: datetime | None,
    importance_score: int,
    task_type: str | None,
    now: datetime | None = None,
) -> int:
    current_time = now or datetime.utcnow()
    urgency_score = calculate_urgency_score(get_relevant_date(due_date, event_date), current_time)
    importance_weight = max(1, min(10, importance_score)) * 2
    task_type_weight = TASK_TYPE_WEIGHTS.get((task_type or "general").lower(), 2)
    return max(0, min(100, urgency_score + importance_weight + task_type_weight))


def calculate_urgency_score(relevant_date: datetime | None, now: datetime | None = None) -> int:
    if relevant_date is None:
        return 0

    current_time = now or datetime.utcnow()
    hours_remaining = (relevant_date - current_time).total_seconds() / 3600

    if hours_remaining < 0:
        return 100
    if hours_remaining <= 24:
        return 80
    if hours_remaining <= 48:
        return 70
    if hours_remaining <= 72:
        return 60
    if hours_remaining <= 168:
        return 45
    if hours_remaining <= 336:
        return 30
    if hours_remaining <= 720:
        return 15
    return 5


def get_priority_label(priority_score: int) -> str:
    if priority_score >= 85:
        return "critical"
    if priority_score >= 65:
        return "high"
    if priority_score >= 35:
        return "medium"
    return "low"


def get_relevant_date(
    due_date: datetime | None,
    event_date: datetime | None,
) -> datetime | None:
    return due_date or event_date


def apply_priority(task: models.Task, now: datetime | None = None) -> None:
    task.priority_score = calculate_priority_score(
        due_date=task.due_date,
        event_date=task.event_date,
        importance_score=task.importance_score,
        task_type=task.task_type,
        now=now,
    )
    task.priority = get_priority_label(task.priority_score)


def recalculate_task_priorities(db: Session, now: datetime | None = None) -> int:
    tasks = db.query(models.Task).filter(models.Task.completed == False).all()
    for task in tasks:
        apply_priority(task, now=now)
    db.commit()
    return len(tasks)
