from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.email_task_processor import (
    EmailProcessingError,
    EmailProcessingReport,
    process_unread_emails,
)


router = APIRouter(prefix="/email-processing", tags=["Email Processing"])


@router.post("/process-unread", response_model=EmailProcessingReport)
def process_unread_email_route(
    max_results: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> EmailProcessingReport:
    try:
        return process_unread_emails(db=db, max_results=max_results)
    except EmailProcessingError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
