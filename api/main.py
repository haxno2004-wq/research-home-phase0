from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from core.database import init_db, list_projects, recent_runs
from core.ai_router import generate, provider_status
from core.task_runner import run_project_task

app = FastAPI(title="HAXNO AI Command Center API", version="0.2.0")
init_db()


class TaskRequest(BaseModel):
    task_name: str = "api-task"
    payload: dict = {}


class PromptRequest(BaseModel):
    prompt: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "haxno-command-center"}


@app.get("/projects")
def projects():
    return [p.to_dict() for p in list_projects()]


@app.get("/runs")
def runs(limit: int = 20):
    return recent_runs(limit)


@app.get("/providers")
def providers():
    return provider_status()


@app.post("/projects/{project_id}/run")
def run_project(project_id: str, request: TaskRequest):
    try:
        return run_project_task(project_id, request.task_name, request.payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/ai/generate")
def ai_generate(request: PromptRequest):
    result = generate(request.prompt)
    if not result["success"]:
        raise HTTPException(status_code=503, detail=result["error"])
    return result
