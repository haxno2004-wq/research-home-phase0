"""HAXNO Research Hub — FastAPI application (UI shell + JSON API).

Runs on 127.0.0.1:8001 alongside the Command Center (dashboard :8501, hub API :8000).
Local-first: loopback binding only; no authentication yet (single local user) — the
authentication foundation ships in Phase 2. See SECURITY_AND_COMPLIANCE.md.

No-fake-content policy: every endpoint below returns data that was actually stored
via the API or explicitly labelled demo data loaded through /api/demo/load.
"""
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from research_hub import db

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="HAXNO Research Hub", version="0.1.0")
db.init_db()


# ---------- request models ----------

class PaperIn(BaseModel):
    title: str
    authors: str = ""
    year: Optional[int] = None
    venue: str = ""
    doi: str = ""
    status: str = "idea"
    journal_name: str = ""
    manuscript_id: str = ""
    submission_date: str = ""
    revision_deadline: str = ""
    decision_date: str = ""
    publication_date: str = ""
    notes: str = ""


class PaperUpdate(BaseModel):
    title: Optional[str] = None
    authors: Optional[str] = None
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    journal_name: Optional[str] = None
    manuscript_id: Optional[str] = None
    submission_date: Optional[str] = None
    revision_deadline: Optional[str] = None
    decision_date: Optional[str] = None
    publication_date: Optional[str] = None
    notes: Optional[str] = None


class StatusIn(BaseModel):
    status: str
    note: str = ""
    actor: str = "local_user"


# ---------- shell ----------

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


# ---------- reference data ----------

@app.get("/api/lifecycle")
def lifecycle():
    return {"statuses": db.LIFECYCLE, "labels": db.STATUS_LABELS,
            "buckets": {k: sorted(v) for k, v in db.BUCKETS.items()}}


# ---------- dashboard ----------

@app.get("/api/summary")
def summary():
    return db.summary()


# ---------- papers ----------

@app.get("/api/papers")
def list_papers(status: str = "", q: str = ""):
    return db.list_papers(status=status or None, q=q.strip() or None)


@app.post("/api/papers")
def create_paper(paper: PaperIn):
    try:
        return db.create_paper(paper.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


def _require_paper(paper_id: str):
    paper = db.get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@app.get("/api/papers/{paper_id}")
def get_paper(paper_id: str):
    return _require_paper(paper_id)


@app.patch("/api/papers/{paper_id}")
def update_paper(paper_id: str, patch: PaperUpdate):
    _require_paper(paper_id)
    fields = patch.model_dump(exclude_unset=True)
    try:
        return db.update_paper(paper_id, fields)
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.post("/api/papers/{paper_id}/status")
def change_status(paper_id: str, body: StatusIn):
    _require_paper(paper_id)
    try:
        return db.change_status(paper_id, body.status, body.note, body.actor)
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.delete("/api/papers/{paper_id}")
def delete_paper(paper_id: str):
    if not db.delete_paper(paper_id):
        raise HTTPException(status_code=404, detail="Paper not found")
    return {"deleted": True}


# ---------- demonstration data (always labelled, never mixed silently) ----------

@app.post("/api/demo/load")
def demo_load():
    return {"loaded": db.demo_load()}


@app.post("/api/demo/clear")
def demo_clear():
    return {"cleared": db.demo_clear()}


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
