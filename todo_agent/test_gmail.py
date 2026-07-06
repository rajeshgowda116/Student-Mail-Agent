import sys

from app.services.gmail_service import GmailServiceError, get_unread_emails


def main() -> None:
    # Reconfigure stdout to support printing Unicode characters in standard Windows consoles
    if sys.stdout.encoding != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except AttributeError:
            pass

    try:
        emails = get_unread_emails(max_results=10)
    except GmailServiceError as exc:
        print(f"Gmail test failed: {exc}")
        return

    print(f"Unread emails fetched: {len(emails)}")

    for email in emails:
        body_preview = email["body"][:200].replace("\n", " ").strip()
        print("-" * 60)
        print(f"Message ID: {email['message_id']}")
        print(f"Sender: {email['sender']}")
        print(f"Subject: {email['subject']}")
        print(f"Date: {email['date']}")
        print(f"Body Preview: {body_preview}")


if __name__ == "__main__":
    main()
