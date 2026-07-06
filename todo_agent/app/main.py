from fastapi import FastAPI, Response, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import models
from app.database import engine, upgrade_database_schema
from app.routes import agent
from app.routes import ai
from app.routes import email_processor
from app.routes import gmail
from app.routes import settings
from app.routes import tasks
from app.services.notifications import start_reminder_scheduler


app = FastAPI(title="AI Gmail To-Do Agent API")


@app.on_event("startup")
def startup_event() -> None:
    # Dynamically upgrade DB schema columns if missing
    upgrade_database_schema()

    # Launch background task reminder check thread
    start_reminder_scheduler()


@app.middleware("http")
async def add_cache_control_headers(request: Request, call_next: any) -> Response:
    response = await call_next(request)
    # Prevent caching of templates and static assets in pywebview
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(tasks.router)
app.include_router(gmail.router)
app.include_router(ai.router)
app.include_router(email_processor.router)
app.include_router(agent.router)
app.include_router(settings.router)


@app.get("/")
def read_root() -> FileResponse:
    return FileResponse("app/templates/index.html")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    return Response(status_code=204)
