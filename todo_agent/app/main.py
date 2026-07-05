from fastapi import FastAPI

from app import models
from app.database import engine
from app.routes import tasks


models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Gmail To-Do Agent API")

app.include_router(tasks.router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "AI Gmail To-Do Agent API is running"}
