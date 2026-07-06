from app import models
from app.database import SessionLocal
from app.database import engine
from app.services.email_task_processor import EmailProcessingError, process_unread_emails


def main() -> None:
    models.Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        report = process_unread_emails(db=db, max_results=10)
    except EmailProcessingError as exc:
        print(f"Email processing failed: {exc}")
        return
    finally:
        db.close()

    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
