import unittest
from datetime import datetime, timedelta

from app.services.ai_email_analyzer import EmailAnalysis
from app.services.priority_service import calculate_priority_score, get_priority_label


class PriorityServiceTests(unittest.TestCase):
    def test_student_task_priority_order(self) -> None:
        now = datetime(2026, 7, 6, 9, 0, 0)

        assignment_score = calculate_priority_score(
            due_date=now + timedelta(hours=23),
            event_date=None,
            importance_score=8,
            task_type="assignment",
            now=now,
        )
        exam_score = calculate_priority_score(
            due_date=None,
            event_date=now + timedelta(hours=71),
            importance_score=10,
            task_type="exam",
            now=now,
        )
        form_score = calculate_priority_score(
            due_date=now + timedelta(days=10),
            event_date=None,
            importance_score=7,
            task_type="form",
            now=now,
        )
        lab_score = calculate_priority_score(
            due_date=None,
            event_date=None,
            importance_score=8,
            task_type="lab",
            now=now,
        )

        self.assertEqual(assignment_score, 100)
        self.assertEqual(exam_score, 90)
        self.assertEqual(form_score, 49)
        self.assertEqual(lab_score, 23)
        self.assertGreater(assignment_score, exam_score)
        self.assertGreater(exam_score, form_score)
        self.assertGreater(form_score, lab_score)

    def test_priority_label_thresholds(self) -> None:
        self.assertEqual(get_priority_label(85), "critical")
        self.assertEqual(get_priority_label(65), "high")
        self.assertEqual(get_priority_label(35), "medium")
        self.assertEqual(get_priority_label(34), "low")


class EmailAnalysisSchemaTests(unittest.TestCase):
    def test_exam_event_is_valid_task(self) -> None:
        analysis = EmailAnalysis(
            summary="The DBMS examination is scheduled for July 10, 2026.",
            is_task=True,
            task_title="Prepare for DBMS Examination",
            description="Prepare for the DBMS examination scheduled on July 10, 2026.",
            task_type="exam",
            due_date=None,
            event_date=datetime(2026, 7, 10, 23, 59, 0),
            importance_score=10,
            priority="high",
        )

        self.assertTrue(analysis.is_task)
        self.assertEqual(analysis.task_type, "exam")
        self.assertIsNone(analysis.due_date)
        self.assertIsNotNone(analysis.event_date)

    def test_newsletter_is_valid_non_task(self) -> None:
        analysis = EmailAnalysis(
            summary="The department shared its monthly newsletter.",
            is_task=False,
            task_title=None,
            description=None,
            task_type=None,
            due_date=None,
            event_date=None,
            importance_score=1,
            priority="low",
        )

        self.assertFalse(analysis.is_task)


if __name__ == "__main__":
    unittest.main()
