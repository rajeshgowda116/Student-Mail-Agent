from app import models
from app.database import engine
from app.services.gmail_agent_service import GmailAgentError, run_gmail_agent


def main() -> None:
    models.Base.metadata.create_all(bind=engine)

    try:
        report = run_gmail_agent(max_results=10)
    except GmailAgentError as exc:
        safe_print(f"LangGraph Gmail agent failed: {exc}")
        return

    safe_print(f"Emails processed: {report.processed}")
    safe_print(f"Tasks created: {report.tasks_created}")
    safe_print(f"Summaries saved: {report.summaries_saved}")
    safe_print(f"Duplicates skipped: {report.duplicates_skipped}")
    safe_print(f"Errors: {len(report.errors)}")

    for error in report.errors:
        safe_print(f"- Error: {error}")

    for result in report.results:
        safe_print(
            "- "
            f"{result.message_id} | "
            f"{result.subject} | "
            f"is_task={result.is_task} | "
            f"action={result.action} | "
            f"status={result.status}"
        )


def safe_print(message: str) -> None:
    print(message.encode("ascii", errors="replace").decode("ascii"))


if __name__ == "__main__":
    main()
