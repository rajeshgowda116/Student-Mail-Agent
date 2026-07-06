from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.services.ai_email_analyzer import (
    AIEmailAnalyzerError,
    EmailAnalysis,
    analyze_email,
)


router = APIRouter(prefix="/ai", tags=["AI Email Analyzer"])


class EmailAnalysisRequest(BaseModel):
    subject: str
    body: str
    email_date: datetime | None = None


@router.post("/analyze-email", response_model=EmailAnalysis)
def analyze_email_route(request: EmailAnalysisRequest) -> EmailAnalysis:
    try:
        email_date = request.email_date.isoformat() if request.email_date else None
        return analyze_email(
            subject=request.subject,
            body=request.body,
            email_date=email_date,
        )
    except AIEmailAnalyzerError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
