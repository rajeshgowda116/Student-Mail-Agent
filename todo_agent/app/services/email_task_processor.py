from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app import crud, schemas
from app.models import EmailSummary, Task
from app.services.ai_email_analyzer import AIEmailAnalyzerError, EmailAnalysis, analyze_email
from app.services.gmail_service import GmailServiceError, get_unread_emails
from app.services.priority_service import calculate_priority_score, get_priority_label


class EmailProcessingError(Exception):
    """Raised when unread email processing cannot be completed."""


class ProcessedEmailResult(BaseModel):
    message_id: str
    subject: str
    action: str
    analysis: EmailAnalysis | None = None
    task_id: int | None = None
    summary_id: int | None = None
    reason: str | None = None

    model_config = ConfigDict(from_attributes=True)


class EmailProcessingReport(BaseModel):
    fetched: int
    analyzed: int
    tasks_created: int
    summaries_saved: int
    duplicates_skipped: int
    errors: int
    results: list[ProcessedEmailResult]


def process_unread_emails(db: Session, max_results: int = 10) -> EmailProcessingReport:
    try:
        emails = get_unread_emails(max_results=max_results)
    except GmailServiceError as exc:
        raise EmailProcessingError(str(exc)) from exc

    results: list[ProcessedEmailResult] = []

    for email in emails:
        message_id = email.get("message_id", "")
        subject = email.get("subject", "")

        if not message_id:
            results.append(
                ProcessedEmailResult(
                    message_id="",
                    subject=subject,
                    action="error",
                    reason="Email is missing a Gmail message ID.",
                )
            )
            continue

        try:
            analysis = analyze_email(
                subject=subject,
                body=email.get("body", ""),
                email_date=email.get("date") or None,
            )
        except AIEmailAnalyzerError as exc:
            results.append(
                ProcessedEmailResult(
                    message_id=message_id,
                    subject=subject,
                    action="error",
                    reason=str(exc),
                )
            )
            continue

        existing_task = crud.get_task_by_source_email_id(db, message_id)
        existing_summary = crud.get_email_summary_by_source_email_id(db, message_id)

        if existing_task or existing_summary:
            results.append(
                ProcessedEmailResult(
                    message_id=message_id,
                    subject=subject,
                    action="skipped_duplicate",
                    analysis=analysis,
                    task_id=existing_task.id if existing_task else None,
                    summary_id=existing_summary.id if existing_summary else None,
                    reason="This Gmail message was analyzed again and was already processed.",
                )
            )
            continue

        if analysis.is_task:
            task = _create_task_from_analysis(db, message_id, analysis)
            results.append(
                ProcessedEmailResult(
                    message_id=message_id,
                    subject=subject,
                    action="task_created",
                    analysis=analysis,
                    task_id=task.id,
                )
            )
        else:
            summary = _save_non_task_summary(db, email, analysis)
            results.append(
                ProcessedEmailResult(
                    message_id=message_id,
                    subject=subject,
                    action="summary_saved",
                    analysis=analysis,
                    summary_id=summary.id,
                )
            )

    return _build_report(fetched=len(emails), results=results)


def _create_task_from_analysis(
    db: Session,
    message_id: str,
    analysis: EmailAnalysis,
) -> Task:
    due_date = _to_naive_datetime(analysis.due_date)
    event_date = _to_naive_datetime(analysis.event_date)
    priority_score = calculate_priority_score(
        due_date=due_date,
        event_date=event_date,
        importance_score=analysis.importance_score,
        task_type=analysis.task_type,
    )
    return crud.create_task_from_email(
        db,
        schemas.TaskCreateFromEmail(
            title=analysis.task_title or "Untitled Email Task",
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


def _save_non_task_summary(
    db: Session,
    email: dict[str, str],
    analysis: EmailAnalysis,
) -> EmailSummary:
    return crud.create_email_summary(
        db,
        schemas.EmailSummaryCreate(
            source_email_id=email["message_id"],
            sender=email.get("sender"),
            subject=email.get("subject"),
            summary=analysis.summary,
            received_date=email.get("date"),
        ),
    )


def _to_naive_datetime(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=None)


def _build_report(fetched: int, results: list[ProcessedEmailResult]) -> EmailProcessingReport:
    return EmailProcessingReport(
        fetched=fetched,
        analyzed=sum(1 for result in results if result.analysis is not None),
        tasks_created=sum(1 for result in results if result.action == "task_created"),
        summaries_saved=sum(1 for result in results if result.action == "summary_saved"),
        duplicates_skipped=sum(1 for result in results if result.action == "skipped_duplicate"),
        errors=sum(1 for result in results if result.action == "error"),
        results=results,
    )
