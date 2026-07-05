from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import models
from app.database import engine
from app.routes import tasks


models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Gmail To-Do Agent API")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(tasks.router)


@app.get("/")
def read_root() -> FileResponse:
    return FileResponse("app/templates/index.html")
