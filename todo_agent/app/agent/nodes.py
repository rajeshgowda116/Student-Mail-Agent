from datetime import datetime
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from app import crud, schemas
from app.agent.state import GmailAgentState
from app.database import SessionLocal
from app.services.ai_email_analyzer import AIEmailAnalyzerError, analyze_email
from app.services.priority_service import calculate_priority_score, get_priority_label


def fetch_email(state: GmailAgentState) -> GmailAgentState:
    current_email = state.get("current_email")

    if current_email is None:
        emails = state.get("emails", [])
        current_email = emails[0] if emails else None

    if not current_email:
        return {"current_email": None, "status": "no_email", "error": None}

    if not current_email.get("message_id"):
        return {
            "current_email": current_email,
            "action": "error",
            "status": "error",
            "error": "Email is missing a Gmail message ID.",
        }

    return {"current_email": current_email, "status": "email_ready", "error": None}


def analyze_email_node(state: GmailAgentState) -> GmailAgentState:
    current_email = state.get("current_email")
    if not current_email:
        return {"status": "no_email", "error": None}

    print("Analyzing email...")

    try:
        analysis = analyze_email(
            subject=str(current_email.get("subject", "")),
            body=str(current_email.get("body", "")),
            email_date=current_email.get("date") or None,
        )
    except AIEmailAnalyzerError as exc:
        return {"action": "error", "status": "error", "error": str(exc)}

    return {"analysis": analysis, "status": "analyzed", "error": None}


def detect_task(state: GmailAgentState) -> GmailAgentState:
    analysis = state.get("analysis")
    if analysis is None:
        return {
            "action": "error",
            "status": "error",
            "error": state.get("error") or "Email analysis is missing.",
        }

    if analysis.is_task:
        print("Task detected.")
    else:
        print("Non-task email detected.")

    return {"is_task": analysis.is_task, "status": "task_detected", "error": None}


def create_todo(state: GmailAgentState) -> GmailAgentState:
    current_email = state.get("current_email")
    analysis = state.get("analysis")

    if not current_email or not current_email.get("message_id"):
        return {"action": "error", "status": "error", "error": "Email message ID is missing."}

    if analysis is None:
        return {"action": "error", "status": "error", "error": "Email analysis is missing."}

    if not analysis.task_title:
        return {"action": "error", "status": "error", "error": "Task title is missing."}

    message_id = str(current_email["message_id"])
    db = SessionLocal()

    try:
        existing_task = crud.get_task_by_source_email_id(db, message_id)
        existing_summary = crud.get_email_summary_by_source_email_id(db, message_id)

        if existing_task:
            print("Duplicate task skipped.")
            return {
                "action": "skipped_duplicate",
                "status": "duplicate_task",
                "created_task_id": existing_task.id,
                "existing_task_id": existing_task.id,
                "error": None,
            }

        if existing_summary:
            print("Duplicate summary skipped.")
            return {
                "action": "skipped_duplicate",
                "status": "duplicate_summary",
                "saved_summary_id": existing_summary.id,
                "existing_summary_id": existing_summary.id,
                "error": None,
            }

        print("Creating To-Do...")
        due_date = _to_naive_datetime(analysis.due_date)
        event_date = _to_naive_datetime(analysis.event_date)
        priority_score = calculate_priority_score(
            due_date=due_date,
            event_date=event_date,
            importance_score=analysis.importance_score,
            task_type=analysis.task_type,
        )
        task = crud.create_task_from_email(
            db,
            schemas.TaskCreateFromEmail(
                title=analysis.task_title,
                description=analysis.description,
                task_type=analysis.task_type,
                due_date=due_date,
                event_date=event_date,
                importance_score=analysis.importance_score,
                priority_score=priority_score,
                priority=get_priority_label(priority_score),
                source_email_id=message_id,
            ),
        )
        print("Task created successfully.")
        return {
            "action": "create_todo",
            "status": "task_created",
            "created_task_id": task.id,
            "error": None,
        }
    except SQLAlchemyError as exc:
        db.rollback()
        return {"action": "error", "status": "error", "error": str(exc)}
    finally:
        db.close()


def save_summary(state: GmailAgentState) -> GmailAgentState:
    current_email = state.get("current_email")
    analysis = state.get("analysis")

    if not current_email or not current_email.get("message_id"):
        return {"action": "error", "status": "error", "error": "Email message ID is missing."}

    if analysis is None:
        return {"action": "error", "status": "error", "error": "Email analysis is missing."}

    message_id = str(current_email["message_id"])
    db = SessionLocal()

    try:
        existing_task = crud.get_task_by_source_email_id(db, message_id)
        existing_summary = crud.get_email_summary_by_source_email_id(db, message_id)

        if existing_task:
            print("Duplicate task skipped.")
            return {
                "action": "skipped_duplicate",
                "status": "duplicate_task",
                "created_task_id": existing_task.id,
                "existing_task_id": existing_task.id,
                "error": None,
            }

        if existing_summary:
            print("Duplicate summary skipped.")
            return {
                "action": "skipped_duplicate",
                "status": "duplicate_summary",
                "saved_summary_id": existing_summary.id,
                "existing_summary_id": existing_summary.id,
                "error": None,
            }

        print("Saving email summary...")
        summary = crud.create_email_summary(
            db,
            schemas.EmailSummaryCreate(
                source_email_id=message_id,
                sender=_optional_str(current_email.get("sender")),
                subject=_optional_str(current_email.get("subject")),
                summary=analysis.summary,
                received_date=_optional_str(current_email.get("date")),
            ),
        )
        print("Email summary saved successfully.")
        return {
            "action": "save_summary",
            "status": "summary_saved",
            "saved_summary_id": summary.id,
            "error": None,
        }
    except SQLAlchemyError as exc:
        db.rollback()
        return {"action": "error", "status": "error", "error": str(exc)}
    finally:
        db.close()


def route_email(state: GmailAgentState) -> str:
    if state.get("current_email") and state.get("status") != "error":
        return "email"
    return "no_email"


def route_analysis(state: GmailAgentState) -> str:
    if state.get("analysis") is not None:
        return "analyzed"
    return "stop"


def route_task(state: GmailAgentState) -> str:
    if state.get("status") == "error" or state.get("analysis") is None:
        return "error"
    return "task" if state.get("is_task") is True else "summary"


def _to_naive_datetime(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=None)


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)
