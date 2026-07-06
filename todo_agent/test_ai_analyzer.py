from app.services.ai_email_analyzer import AIEmailAnalyzerError, analyze_email


SAMPLE_EMAILS = [
    {
        "name": "Task with deadline",
        "subject": "Machine Learning Assignment",
        "body": "Complete Assignment 3 and submit it before 15 July 2026.",
        "email_date": "2026-07-05T10:30:00+05:30",
    },
    {
        "name": "Task without deadline",
        "subject": "DBMS Lab Record",
        "body": "All students must complete the DBMS lab record.",
        "email_date": "2026-07-05T10:30:00+05:30",
    },
    {
        "name": "Informational email",
        "subject": "Guest Lecture Announcement",
        "body": "The department is organizing a guest lecture on Artificial Intelligence.",
        "email_date": "2026-07-05T10:30:00+05:30",
    },
    {
        "name": "Relative deadline",
        "subject": "Project Report",
        "body": "Submit your project report by tomorrow.",
        "email_date": "2026-07-05T10:30:00+05:30",
    },
    {
        "name": "Ambiguous deadline",
        "subject": "Assignment Reminder",
        "body": "Please complete your assignment soon.",
        "email_date": "2026-07-05T10:30:00+05:30",
    },
]


def main() -> None:
    for sample in SAMPLE_EMAILS:
        print("=" * 70)
        print(sample["name"])

        try:
            analysis = analyze_email(
                subject=sample["subject"],
                body=sample["body"],
                email_date=sample["email_date"],
            )
        except AIEmailAnalyzerError as exc:
            print(f"AI analysis failed: {exc}")
            continue

        print(analysis.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
