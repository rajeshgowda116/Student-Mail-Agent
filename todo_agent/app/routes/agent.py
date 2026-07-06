from fastapi import APIRouter, HTTPException, Query, status

from app.services.gmail_agent_service import (
    GmailAgentError,
    GmailAgentReport,
    run_gmail_agent,
)


router = APIRouter(prefix="/agent", tags=["LangGraph Gmail Agent"])


@router.post("/run", response_model=GmailAgentReport)
def run_agent_route(max_results: int = Query(default=10, ge=1, le=50)) -> GmailAgentReport:
    try:
        return run_gmail_agent(max_results=max_results)
    except GmailAgentError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
