from typing import Any, TypedDict

from app.services.ai_email_analyzer import EmailAnalysis


class GmailAgentState(TypedDict, total=False):
    emails: list[dict[str, Any]]
    current_email: dict[str, Any] | None
    analysis: EmailAnalysis | None
    is_task: bool
    created_task_id: int | None
    saved_summary_id: int | None
    existing_task_id: int | None
    existing_summary_id: int | None
    action: str
    status: str
    error: str | None
