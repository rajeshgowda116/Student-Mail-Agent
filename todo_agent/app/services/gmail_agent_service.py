from pydantic import BaseModel, ConfigDict

from app.agent.graph import gmail_agent_graph
from app.agent.state import GmailAgentState
from app.services.gmail_service import (
    GmailServiceError,
    get_gmail_service,
    get_unread_emails,
    mark_email_as_read,
)


class GmailAgentError(Exception):
    """Raised when the Gmail LangGraph agent cannot start."""


class GmailAgentEmailResult(BaseModel):
    message_id: str
    subject: str
    is_task: bool | None = None
    action: str
    status: str
    task_id: int | None = None
    summary_id: int | None = None
    error: str | None = None

    model_config = ConfigDict(from_attributes=True)


class GmailAgentReport(BaseModel):
    processed: int
    tasks_created: int
    summaries_saved: int
    duplicates_skipped: int
    errors: list[str]
    results: list[GmailAgentEmailResult]


def run_gmail_agent(max_results: int = 10) -> GmailAgentReport:
    _safe_print("Running Gmail AI Agent...")

    from app.database import SessionLocal
    from app import crud

    db = SessionLocal()
    try:
        settings = crud.get_app_settings(db)
        gmail_query = settings.gmail_query
        mark_as_read = settings.gmail_mark_as_read
    finally:
        db.close()

    try:
        emails = get_unread_emails(query=gmail_query, max_results=max_results)
    except GmailServiceError as exc:
        raise GmailAgentError(str(exc)) from exc

    _safe_print(f"Fetched {len(emails)} emails matching query '{gmail_query}'.")

    results: list[GmailAgentEmailResult] = []
    errors: list[str] = []

    gmail_service = None
    if mark_as_read and emails:
        try:
            gmail_service = get_gmail_service()
        except Exception as exc:
            _safe_print(f"Could not initialize Gmail service for marking as read: {exc}")

    for email in emails:
        subject = email.get("subject", "")
        message_id = email.get("message_id", "")
        _safe_print(f"Processing email: {subject or '(no subject)'}")

        try:
            final_state = gmail_agent_graph.invoke({"current_email": email})
        except Exception as exc:
            error = str(exc)
            errors.append(error)
            results.append(
                GmailAgentEmailResult(
                    message_id=message_id,
                    subject=subject,
                    action="error",
                    status="error",
                    error=error,
                )
            )
            continue

        result = _state_to_result(final_state)
        if result.error:
            errors.append(result.error)
        else:
            if mark_as_read and gmail_service and message_id:
                try:
                    mark_email_as_read(gmail_service, message_id)
                except Exception as exc:
                    _safe_print(f"Could not mark message {message_id} as read: {exc}")
        results.append(result)

    _safe_print("Agent processing complete.")
    return GmailAgentReport(
        processed=len(results),
        tasks_created=sum(1 for result in results if result.status == "task_created"),
        summaries_saved=sum(1 for result in results if result.status == "summary_saved"),
        duplicates_skipped=sum(
            1
            for result in results
            if result.status in {"duplicate_task", "duplicate_summary"}
            or result.action == "skipped_duplicate"
        ),
        errors=errors,
        results=results,
    )


def _state_to_result(state: GmailAgentState) -> GmailAgentEmailResult:
    current_email = state.get("current_email") or {}
    analysis = state.get("analysis")
    action = state.get("action") or "none"
    status = state.get("status") or "unknown"

    return GmailAgentEmailResult(
        message_id=str(current_email.get("message_id", "")),
        subject=str(current_email.get("subject", "")),
        is_task=state.get("is_task") if analysis is not None else None,
        action=action,
        status=status,
        task_id=state.get("created_task_id") or state.get("existing_task_id"),
        summary_id=state.get("saved_summary_id") or state.get("existing_summary_id"),
        error=state.get("error"),
    )


def _safe_print(message: str) -> None:
    print(message.encode("ascii", errors="replace").decode("ascii"))
