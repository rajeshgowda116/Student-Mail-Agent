from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_type: Mapped[str | None] = mapped_column(String, nullable=True)
    due_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    event_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    importance_score: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    priority_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    priority: Mapped[str] = mapped_column(String, default="medium", nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_email_id: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )


class EmailSummary(Base):
    __tablename__ = "email_summaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_email_id: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    sender: Mapped[str | None] = mapped_column(String, nullable=True)
    subject: Mapped[str | None] = mapped_column(String, nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    received_date: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )


class AppSettings(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    gmail_sync_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    gmail_sync_interval_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reminder_minutes_before_due: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    startup_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    display_duration_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    dark_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gmail_query: Mapped[str] = mapped_column(
        String,
        default="is:unread (exam OR assignment OR homework OR lab OR project OR placement OR internship OR fee OR registration OR form OR presentation OR seminar OR department OR university OR college OR school OR syllabus OR class OR lecture OR quiz OR test OR webinar OR meeting OR workshop OR session OR event) -alison.com -alison",
        nullable=False,
    )
    gmail_mark_as_read: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
