import json
import os
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator


DEFAULT_MODEL = "gemini-2.5-flash"
DEFAULT_END_OF_DAY_TIME = "23:59:00"

TaskType = Literal[
    "assignment",
    "homework",
    "exam",
    "form",
    "registration",
    "project",
    "lab",
    "meeting",
    "presentation",
    "seminar",
    "placement",
    "internship",
    "fee",
    "document",
    "general",
]
PriorityLabel = Literal["low", "medium", "high", "critical"]


class AIEmailAnalyzerError(Exception):
    """Raised when AI email analysis cannot be completed safely."""


class EmailAnalysis(BaseModel):
    summary: str
    is_task: bool
    task_title: str | None
    description: str | None
    task_type: TaskType | None
    due_date: datetime | None
    event_date: datetime | None
    importance_score: int = Field(ge=1, le=10)
    priority: PriorityLabel

    model_config = ConfigDict(extra="forbid")

    @field_validator("summary")
    @classmethod
    def summary_must_not_be_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("summary cannot be empty")
        return value.strip()

    @model_validator(mode="after")
    def validate_task_fields(self) -> "EmailAnalysis":
        if self.is_task:
            if not self.task_title or not self.task_title.strip():
                raise ValueError("task_title is required when is_task is true")
            if not self.description or not self.description.strip():
                raise ValueError("description is required when is_task is true")
            if self.task_type is None:
                raise ValueError("task_type is required when is_task is true")
            self.task_title = self.task_title.strip()
            self.description = self.description.strip()
            return self

        if (
            self.task_title is not None
            or self.description is not None
            or self.task_type is not None
            or self.due_date is not None
            or self.event_date is not None
        ):
            raise ValueError("non-task emails must not include task fields, due_date, or event_date")
        if self.importance_score != 1:
            raise ValueError("non-task emails must use importance_score 1")
        if self.priority != "low":
            raise ValueError("non-task emails must use low priority")
        return self


class GeminiEmailAnalysis(BaseModel):
    summary: str = Field(description="Short one to three sentence email summary.")
    is_task: bool = Field(description="True only if the email clearly requires user action.")
    task_title: str | None = Field(description="Short actionable task title, or null.")
    description: str | None = Field(description="Short task description, or null.")
    task_type: TaskType | None = Field(description="Strict task type, or null for non-task emails.")
    due_date: str | None = Field(description="ISO 8601 due date-time, or null.")
    event_date: str | None = Field(description="ISO 8601 event date-time, or null.")
    importance_score: int = Field(ge=1, le=10)
    priority: PriorityLabel


SYSTEM_INSTRUCTION = f"""
You are an email analysis system for student and productivity emails.

Your job:
- Summarize the email in one to three clear sentences.
- Decide whether the email clearly requires the recipient to perform an action.
- Be conservative. If action is unclear, set is_task to false.
- Extract a concise actionable task title only when is_task is true.
- Extract a short task description only when is_task is true.
- Detect important academic events as tasks when preparation or attendance is clearly useful.
- Use due_date when the user must complete something before a deadline.
- Use event_date when an important event happens on a specific date.
- Never invent deadlines or event dates.
- Return dates only when the email explicitly gives enough information.
- If only a date is provided and no time is provided, use {DEFAULT_END_OF_DAY_TIME}.
- Resolve relative dates such as "tomorrow" or "next Monday" only when email_date is provided.
- If a date is ambiguous, return null.
- Use a strict task_type from: assignment, homework, exam, form, registration, project,
  lab, meeting, presentation, seminar, placement, internship, fee, document, general.
- Generate short actionable task titles such as "Submit ML Assignment 3",
  "Prepare for DBMS Exam", "Fill Placement Registration Form", or "Attend Project Review Meeting".
- Set importance_score from 1 to 10 based on academic or administrative importance.
- Use 10 for final/university exams or critical mandatory requirements.
- Use 9 for internal exams, important project submissions, or mandatory placement deadlines.
- Use 8 for assignments, project reviews, lab submissions, or mandatory document submissions.
- Use 7 for presentations, seminars, or important registrations.
- Use 6 for homework, normal forms, or meetings.
- Use 5 for normal academic activity.
- Use 1 to 4 for optional or low-impact items.
- Do not give every task importance_score 10.
- The priority field is contextual only; Python will calculate the final stored priority.
- For non-task emails, task_title, description, task_type, due_date, and event_date must be null,
  importance_score must be 1, and priority must be low.

Task examples include assignments, homework, submissions, mandatory meetings,
registration, forms, lab records, fees, exams, internal assessments, presentations,
seminars, placement activities, internship requirements, and document submissions.

Important event examples:
- "DBMS examination will be conducted on July 20" -> create "Prepare for DBMS Exam",
  task_type exam, event_date July 20.
- "Project presentation is scheduled for July 12" -> create "Prepare for Project Presentation",
  task_type presentation, event_date July 12.

Non-task examples include announcements, newsletters, promotional emails, confirmations,
welcome emails, educational content, successful submission confirmations, past events,
and social notifications.
""".strip()


def analyze_email(subject: str, body: str, email_date: str | None = None) -> EmailAnalysis:
    if not subject.strip() and not body.strip():
        raise AIEmailAnalyzerError("Email subject and body cannot both be empty.")

    api_key = _get_gemini_api_key()
    client, types = _get_gemini_client(api_key)
    prompt = _build_prompt(subject=subject, body=body, email_date=email_date)

    try:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=GeminiEmailAnalysis,
            ),
        )
    except Exception as exc:
        raise AIEmailAnalyzerError(f"Gemini email analysis request failed: {exc}") from exc

    raw_analysis = _extract_structured_response(response)
    normalized = _normalize_due_date(raw_analysis)

    try:
        return EmailAnalysis.model_validate(normalized)
    except ValidationError as exc:
        raise AIEmailAnalyzerError("Gemini returned invalid email analysis data.") from exc


def _get_gemini_api_key() -> str:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise AIEmailAnalyzerError("GEMINI_API_KEY environment variable is not configured.")
    return api_key


def _get_gemini_client(api_key: str) -> tuple[Any, Any]:
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise AIEmailAnalyzerError(
            "Google Gemini SDK is not installed. Run pip install -r requirements.txt."
        ) from exc

    return genai.Client(api_key=api_key), types


def _build_prompt(subject: str, body: str, email_date: str | None) -> str:
    reference_date = email_date or "Not provided"
    return f"""
Analyze this email.

Email received date:
{reference_date}

Subject:
{subject.strip()}

Body:
{body.strip()}
""".strip()


def _extract_structured_response(response: Any) -> dict[str, Any]:
    parsed = getattr(response, "parsed", None)

    if isinstance(parsed, BaseModel):
        return parsed.model_dump()

    if isinstance(parsed, dict):
        return parsed

    response_text = getattr(response, "text", None)
    if not response_text:
        raise AIEmailAnalyzerError("Gemini returned an empty response.")

    try:
        parsed_json = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise AIEmailAnalyzerError("Gemini returned invalid JSON.") from exc

    if not isinstance(parsed_json, dict):
        raise AIEmailAnalyzerError("Gemini response must be a JSON object.")

    return parsed_json


def _normalize_due_date(raw_analysis: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(raw_analysis)
    for field_name in ("due_date", "event_date"):
        date_value = normalized.get(field_name)
        if isinstance(date_value, str) and _is_date_only(date_value):
            normalized[field_name] = f"{date_value}T{DEFAULT_END_OF_DAY_TIME}"

    return normalized


def _is_date_only(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False
