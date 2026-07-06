from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db
from app.services.gmail_service import GmailServiceError, get_unread_emails


router = APIRouter(prefix="/gmail", tags=["Gmail"])


@router.get("/unread")
def read_unread_emails(
    max_results: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    try:
        settings = crud.get_app_settings(db)
        return get_unread_emails(query=settings.gmail_query, max_results=max_results)
    except GmailServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get("/latest")
def read_latest_emails(
    max_results: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    try:
        return get_unread_emails(query="label:INBOX", max_results=max_results)
    except GmailServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get("/summaries", response_model=list[schemas.EmailSummaryResponse])
def get_all_summaries(db: Session = Depends(get_db)):
    return crud.get_all_email_summaries(db)


@router.delete("/summaries/{summary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_summary(summary_id: int, db: Session = Depends(get_db)):
    summary = crud.delete_email_summary(db, summary_id)
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Email summary with ID {summary_id} was not found.",
        )
    return None
