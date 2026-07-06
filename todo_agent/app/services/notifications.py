import subprocess
import threading
import time
from datetime import datetime
from typing import Any

from app import models
from app.database import SessionLocal
from app import crud
from app.services.priority_service import get_relevant_date


def send_toast_notification(title: str, message: str) -> None:
    """Sends a native Windows Toast notification using PowerShell."""
    t = title.replace("'", "''")
    m = message.replace("'", "''")

    # Modern XML-based Windows Toast Notification using WinRT
    ps_script = f"""
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null
    $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
    $toastXml = [Windows.Data.Xml.Dom.XmlDocument]::new()
    $toastXml.LoadXml($template.GetXml())
    $toastXml.GetElementsByTagName('text').Item(0).AppendChild($toastXml.CreateTextNode('{t}')) | Out-Null
    $toastXml.GetElementsByTagName('text').Item(1).AppendChild($toastXml.CreateTextNode('{m}')) | Out-Null
    $toast = [Windows.UI.Notifications.ToastNotification]::new($toastXml)
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('To-Do Agent').Show($toast)
    """

    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            check=True
        )
        print(f"Windows toast sent successfully: {title}")
    except Exception as exc:
        print(f"Failed to send toast notification: {exc}")


def reminder_scheduler_loop() -> None:
    """Background polling loop that checks for upcoming deadlines and triggers notifications."""
    print("Starting background task reminder scheduler loop...")
    while True:
        try:
            db = SessionLocal()
            try:
                settings = crud.get_app_settings(db)
                if settings.reminder_enabled:
                    reminder_limit_minutes = settings.reminder_minutes_before_due
                    now = datetime.utcnow()

                    # Query all incomplete tasks with a deadline or event date where reminder has not been sent
                    tasks = (
                        db.query(models.Task)
                        .filter(
                            models.Task.completed == False,
                            models.Task.reminder_sent == False,
                        )
                        .all()
                    )

                    for task in tasks:
                        relevant_date = get_relevant_date(task.due_date, task.event_date)
                        if relevant_date is None:
                            continue

                        # Calculate difference in minutes (stored dates are naive UTC/local)
                        diff_minutes = (relevant_date - now).total_seconds() / 60.0

                        # Trigger reminder if deadline is within the reminder window
                        # We only remind if the task is due soon but not yet overdue
                        if 0 <= diff_minutes <= reminder_limit_minutes:
                            title = f"Task Due Soon: {task.title}"
                            due_time_str = relevant_date.strftime("%I:%M %p")
                            date_label = "Due" if task.due_date else "Event"
                            msg = f"{date_label} at {due_time_str}. {task.description or ''}"
                            if len(msg) > 120:
                                msg = msg[:117] + "..."

                            send_toast_notification(title, msg)

                            task.reminder_sent = True
                            db.commit()

            finally:
                db.close()
        except Exception as exc:
            print(f"Error in reminder scheduler loop: {exc}")

        # Sleep for 60 seconds before next check
        time.sleep(60)


def start_reminder_scheduler() -> None:
    """Launches the reminder scheduler loop in a background daemon thread."""
    thread = threading.Thread(target=reminder_scheduler_loop, daemon=True)
    thread.start()
