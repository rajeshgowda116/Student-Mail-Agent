from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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


class TaskBase(BaseModel):
    title: str
    description: str | None = None
    task_type: TaskType | None = None
    due_date: datetime | None = None
    event_date: datetime | None = None
    importance_score: int = Field(default=5, ge=1, le=10)
    priority_score: int = Field(default=0, ge=0, le=100)
    priority: PriorityLabel = "medium"


class TaskCreate(TaskBase):
    pass


class TaskCreateFromEmail(TaskBase):
    source_email_id: str


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    task_type: TaskType | None = None
    due_date: datetime | None = None
    event_date: datetime | None = None
    importance_score: int | None = Field(default=None, ge=1, le=10)
    priority_score: int | None = Field(default=None, ge=0, le=100)
    priority: PriorityLabel | None = None
    completed: bool | None = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    task_type: str | None
    due_date: datetime | None
    event_date: datetime | None
    importance_score: int
    priority_score: int
    priority: str
    completed: bool
    source_email_id: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EmailSummaryCreate(BaseModel):
    source_email_id: str
    sender: str | None = None
    subject: str | None = None
    summary: str
    received_date: str | None = None


class EmailSummaryResponse(EmailSummaryCreate):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AppSettingsBase(BaseModel):
    gmail_sync_enabled: bool = False
    gmail_sync_interval_minutes: int = Field(default=30, ge=5, le=1440)
    reminder_enabled: bool = True
    reminder_minutes_before_due: int = Field(default=30, ge=0, le=10080)
    startup_enabled: bool = False
    display_duration_minutes: int = Field(default=5, ge=1, le=60)
    dark_mode: bool = False
    gmail_query: str = "is:unread (exam OR assignment OR homework OR lab OR project OR placement OR internship OR fee OR registration OR form OR presentation OR seminar OR department OR university OR college OR school OR syllabus OR class OR lecture OR quiz OR test) -alison.com -alison"
    gmail_mark_as_read: bool = True


class AppSettingsUpdate(BaseModel):
    gmail_sync_enabled: bool | None = None
    gmail_sync_interval_minutes: int | None = Field(default=None, ge=5, le=1440)
    reminder_enabled: bool | None = None
    reminder_minutes_before_due: int | None = Field(default=None, ge=0, le=10080)
    startup_enabled: bool | None = None
    display_duration_minutes: int | None = Field(default=None, ge=1, le=60)
    dark_mode: bool | None = None
    gmail_query: str | None = None
    gmail_mark_as_read: bool | None = None


class AppSettingsResponse(AppSettingsBase):
    id: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
