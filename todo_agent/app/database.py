from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = "sqlite:///./todo.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    pass


def upgrade_database_schema() -> None:
    # Ensure all tables are created first
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    # Check tasks table columns
    task_columns = [col["name"] for col in inspector.get_columns("tasks")]
    with engine.begin() as conn:
        if "reminder_sent" not in task_columns:
            print("Adding column reminder_sent to tasks table...")
            conn.execute(text("ALTER TABLE tasks ADD COLUMN reminder_sent BOOLEAN DEFAULT 0 NOT NULL"))
        if "task_type" not in task_columns:
            print("Adding column task_type to tasks table...")
            conn.execute(text("ALTER TABLE tasks ADD COLUMN task_type TEXT NULL"))
        if "event_date" not in task_columns:
            print("Adding column event_date to tasks table...")
            conn.execute(text("ALTER TABLE tasks ADD COLUMN event_date DATETIME NULL"))
        if "importance_score" not in task_columns:
            print("Adding column importance_score to tasks table...")
            conn.execute(text("ALTER TABLE tasks ADD COLUMN importance_score INTEGER DEFAULT 5 NOT NULL"))
        if "priority_score" not in task_columns:
            print("Adding column priority_score to tasks table...")
            conn.execute(text("ALTER TABLE tasks ADD COLUMN priority_score INTEGER DEFAULT 0 NOT NULL"))

    # Check app_settings table columns
    settings_columns = [col["name"] for col in inspector.get_columns("app_settings")]
    with engine.begin() as conn:
        if "gmail_query" not in settings_columns:
            print("Adding column gmail_query to app_settings table...")
            conn.execute(text("ALTER TABLE app_settings ADD COLUMN gmail_query TEXT DEFAULT 'is:unread (exam OR assignment OR homework OR lab OR project OR placement OR internship OR fee OR registration OR form OR presentation OR seminar OR department OR university OR college OR school OR syllabus OR class OR lecture OR quiz OR test OR webinar OR meeting OR workshop OR session OR event) -alison.com -alison' NOT NULL"))
        if "gmail_mark_as_read" not in settings_columns:
            print("Adding column gmail_mark_as_read to app_settings table...")
            conn.execute(text("ALTER TABLE app_settings ADD COLUMN gmail_mark_as_read BOOLEAN DEFAULT 1 NOT NULL"))

        # Migrate existing settings row to enable auto-sync and add webinar/meeting keywords
        print("Migrating existing app settings...")
        conn.execute(text(
            "UPDATE app_settings "
            "SET gmail_query = 'is:unread (exam OR assignment OR homework OR lab OR project OR placement OR internship OR fee OR registration OR form OR presentation OR seminar OR department OR university OR college OR school OR syllabus OR class OR lecture OR quiz OR test OR webinar OR meeting OR workshop OR session OR event) -alison.com -alison' "
            "WHERE id = 1 AND (gmail_query = 'is:unread (exam OR assignment OR homework OR lab OR project OR placement OR internship OR fee OR registration OR form OR presentation OR seminar OR department OR university OR college OR school OR syllabus OR class OR lecture OR quiz OR test) -alison.com -alison' OR gmail_query IS NULL)"
        ))
        conn.execute(text(
            "UPDATE app_settings "
            "SET gmail_sync_enabled = 1 "
            "WHERE id = 1"
        ))


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
