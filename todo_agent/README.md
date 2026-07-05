# AI Gmail To-Do Agent API

Phase 1 of this project is a simple To-Do REST API backend. It lets you create, read, update, complete, and delete tasks using FastAPI, SQLAlchemy, SQLite, and Pydantic.

This phase does not include a frontend, Gmail integration, AI integration, authentication, LangGraph, or Docker.

## Project Folder Structure

```text
todo_agent/
|
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── crud.py
│   └── routes/
│       ├── __init__.py
│       └── tasks.py
|
├── requirements.txt
└── README.md
```

## Create a Virtual Environment

From inside the `todo_agent` folder, run:

```powershell
python -m venv venv
```

## Activate the Virtual Environment on Windows

```powershell
venv\Scripts\activate
```

## Install Requirements

```powershell
pip install -r requirements.txt
```

## Run the FastAPI Server

```powershell
uvicorn app.main:app --reload
```

## Open Swagger API Documentation

Open this URL in your browser:

```text
http://127.0.0.1:8000/docs
```

## Test the API in Swagger UI

Use the Swagger page to test every endpoint.

### Create a Task

Open `POST /tasks`, click `Try it out`, and use this sample JSON:

```json
{
  "title": "Complete ML Assignment",
  "description": "Finish Machine Learning Assignment 3",
  "due_date": "2026-07-15T23:59:00",
  "priority": "high"
}
```

Click `Execute`. The response will include the new task ID.

### Get All Tasks

Open `GET /tasks`, click `Try it out`, then click `Execute`.

### Get a Task by ID

Open `GET /tasks/{task_id}`, click `Try it out`, enter a task ID such as `1`, then click `Execute`.

### Update a Task

Open `PUT /tasks/{task_id}`, click `Try it out`, enter the task ID, and send the fields you want to update:

```json
{
  "title": "Complete ML Assignment and Review Notes",
  "priority": "medium",
  "completed": false
}
```

Click `Execute`.

### Mark a Task as Completed

Open `PATCH /tasks/{task_id}/complete`, click `Try it out`, enter the task ID, then click `Execute`.

### Delete a Task

Open `DELETE /tasks/{task_id}`, click `Try it out`, enter the task ID, then click `Execute`.

## File Purposes

- `app/__init__.py` marks the `app` folder as a Python package.
- `app/main.py` creates the FastAPI app, creates database tables, includes the task routes, and defines the root endpoint.
- `app/database.py` creates the SQLite database connection, SQLAlchemy session, base model class, and database dependency.
- `app/models.py` defines the SQLAlchemy `Task` database table.
- `app/schemas.py` defines the Pydantic request and response models used by the API.
- `app/crud.py` contains all database create, read, update, delete, and complete logic.
- `app/routes/__init__.py` marks the `routes` folder as a Python package.
- `app/routes/tasks.py` defines the task API endpoints and calls the CRUD functions.
- `requirements.txt` lists the Python packages needed to run the project.
- `README.md` explains how to set up, run, and test the project.
