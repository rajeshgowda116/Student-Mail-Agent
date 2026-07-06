from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db
from app.services.windows_startup import WindowsStartupError, set_startup_enabled


router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=schemas.AppSettingsResponse)
def read_settings(db: Session = Depends(get_db)):
    return crud.get_app_settings(db)


@router.patch("", response_model=schemas.AppSettingsResponse)
def update_settings(
    settings_update: schemas.AppSettingsUpdate,
    db: Session = Depends(get_db),
):
    previous_settings = crud.get_app_settings(db)
    requested_startup = settings_update.startup_enabled
    previous_startup = previous_settings.startup_enabled

    try:
        if requested_startup is not None and requested_startup != previous_startup:
            set_startup_enabled(requested_startup)

        return crud.update_app_settings(db, settings_update)
    except WindowsStartupError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
