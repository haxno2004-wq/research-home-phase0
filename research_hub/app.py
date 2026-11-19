"""HAXNO Research Hub — FastAPI application (UI shell + JSON API).

Runs on 127.0.0.1:8001 alongside the Command Center (dashboard :8501, hub API
:8000). Phase 2 adds the authentication foundation: on first run a local
administrator account is created via /api/auth/setup; afterwards every /api
endpoint except the auth endpoints requires a session cookie. Passwords use
stdlib scrypt; sessions are opaque tokens stored only as SHA-256 digests.

No-fake-content policy: every endpoint returns data that was actually stored
via the API or explicitly labelled demo data — never simulated results.
"""
import base64
import binascii
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from research_hub import auth, db, documents, journals, storage
from research_hub.sources import base as source_base
from research_hub.sources import crossref, doaj, openalex

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="HAXNO Research Hub", version="0.7.0")
db.init_db()


def current_user(request: Request):
    """Session dependency — 401 unless a valid, unexpired cookie is present."""
    user = auth.session_user(request.cookies.get(auth.SESSION_COOKIE, ""))
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


api = APIRouter(prefix="/api", dependencies=[Depends(current_user)])


# ---------- request models (must be defined before the routes use them) ----------

class SetupIn(BaseModel):
    username: str
    password: str
    display_name: str = ""
    email: str = ""


class LoginIn(BaseModel):
    username: str
    password: str


class ProfileIn(BaseModel):
    display_name: Optional[str] = None
    email: Optional[str] = None
    affiliation: Optional[str] = None
    orcid: Optional[str] = None
    bio: Optional[str] = None


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str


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
    abstract: str = ""
    keywords: str = ""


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
    abstract: Optional[str] = None
    keywords: Optional[str] = None


class RecommendIn(BaseModel):
    """Optional extra text (user-provided) to sharpen recommendations."""
    extra_text: str = ""


class StatusIn(BaseModel):
    status: str
    note: str = ""


class UploadIn(BaseModel):
    filename: str
    content_b64: str
    title: str = ""
    folder: str = ""
    doc_type: str = "manuscript"
    tags: str = ""
    notes: str = ""
    paper_id: str = ""


class VersionUploadIn(BaseModel):
    filename: str
    content_b64: str
    note: str = ""


class DocumentUpdateIn(BaseModel):
    title: Optional[str] = None
    folder: Optional[str] = None
    doc_type: Optional[str] = None
    tags: Optional[str] = None
    notes: Optional[str] = None
    paper_id: Optional[str] = None


def _set_session_cookie(response: Response, token: str):
    response.set_cookie(
        auth.SESSION_COOKIE, token,
        max_age=auth.SESSION_TTL_DAYS * 86400,
        httponly=True, samesite="lax", path="/",
    )  # Secure flag is enabled at deployment (Phase 9, behind TLS).


# ---------- auth endpoints (public) ----------

@app.get("/api/auth/state")
def auth_state(request: Request):
    user = auth.session_user(request.cookies.get(auth.SESSION_COOKIE, ""))
    return {"setup_required": auth.count_users() == 0,
            "authenticated": user is not None,
            "user": auth.public_user(user) if user else None}


@app.post("/api/auth/setup")
def auth_setup(body: SetupIn, response: Response):
    if auth.count_users() > 0:
        raise HTTPException(status_code=409, detail="Setup is already completed — sign in")
    try:
        user = auth.create_user(body.username, body.password,
                                body.display_name.strip(), body.email.strip())
    except auth.UsernameTaken as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    auth.purge_expired()
    token, _ = auth.create_session(user["id"])
    _set_session_cookie(response, token)
    return {"user": auth.public_user(user)}


@app.post("/api/auth/login")
def auth_login(body: LoginIn, response: Response):
    user = auth.get_user_by_login(body.username)
    if not user or not auth.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect username/email or password")
    auth.purge_expired()
    token, _ = auth.create_session(user["id"])
    _set_session_cookie(response, token)
    return {"user": auth.public_user(user)}


@app.post("/api/auth/logout")
def auth_logout(request: Request, response: Response):
    auth.revoke_session(request.cookies.get(auth.SESSION_COOKIE, ""))
    response.delete_cookie(auth.SESSION_COOKIE, path="/")
    return {"ok": True}


# ---------- auth endpoints (session required) ----------

@api.get("/auth/me")
def auth_me(user=Depends(current_user)):
    return user


@api.patch("/auth/me")
def auth_update_me(patch: ProfileIn, user=Depends(current_user)):
    return auth.update_profile(user["id"], patch.model_dump(exclude_unset=True))


@api.post("/auth/change-password")
def auth_change_password(body: PasswordChangeIn, request: Request,
                         user=Depends(current_user)):
    full = auth.get_user(user["id"])
    if not auth.verify_password(body.current_password, full["password_hash"]):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    try:
        new_hash = auth.hash_password(body.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    auth.set_password(user["id"], new_hash)
    auth.revoke_all_for_user(
        user["id"],
        except_token_hash=auth.token_hash(request.cookies.get(auth.SESSION_COOKIE, "")))
    return {"ok": True}


# ---------- shell ----------

def _asset_version() -> str:
    """Cache-buster: newest mtime among the static assets, so any file edit
    automatically invalidates browser caches."""
    stamps = []
    for name in ("index.html", "app.js", "style.css"):
        try:
            stamps.append(int((STATIC_DIR / name).stat().st_mtime))
        except OSError:
            continue
    return str(max(stamps) if stamps else 0)


@app.get("/", include_in_schema=False)
def index():
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    v = _asset_version()
    html = html.replace('href="/static/style.css"',
                        f'href="/static/style.css?v={v}"')
    html = html.replace('src="/static/app.js"', f'src="/static/app.js?v={v}"')
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


# ---------- reference data / dashboard ----------

@api.get("/lifecycle")
def lifecycle():
    return {"statuses": db.LIFECYCLE, "labels": db.STATUS_LABELS,
            "buckets": {k: sorted(v) for k, v in db.BUCKETS.items()}}


@api.get("/summary")
def summary():
    return db.summary()


# ---------- papers ----------

@api.get("/papers")
def list_papers(status: str = "", q: str = ""):
    return db.list_papers(status=status or None, q=q.strip() or None)


@api.post("/papers")
def create_paper(paper: PaperIn, user=Depends(current_user)):
    try:
        return db.create_paper(paper.model_dump(), actor=user["username"])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


def _require_paper(paper_id: str):
    paper = db.get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@api.get("/papers/{paper_id}")
def get_paper(paper_id: str):
    paper = _require_paper(paper_id)
    paper["sources"] = db.get_sources(paper_id)
    return paper


@api.patch("/papers/{paper_id}")
def update_paper(paper_id: str, patch: PaperUpdate, user=Depends(current_user)):
    _require_paper(paper_id)
    try:
        return db.update_paper(paper_id, patch.model_dump(exclude_unset=True),
                               actor=user["username"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.post("/papers/{paper_id}/status")
def change_status(paper_id: str, body: StatusIn, user=Depends(current_user)):
    """The authenticated user is always the recorded actor — the client cannot
    forge attribution."""
    _require_paper(paper_id)
    try:
        return db.change_status(paper_id, body.status, body.note, user["username"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.delete("/papers/{paper_id}")
def delete_paper(paper_id: str):
    if not db.delete_paper(paper_id):
        raise HTTPException(status_code=404, detail="Paper not found")
    return {"deleted": True}


# ---------- document library ----------

def _decode_upload(payload_b64: str) -> bytes:
    try:
        return base64.b64decode(payload_b64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=422, detail="File payload is not valid base64")


@api.get("/documents")
def list_documents(q: str = "", folder: str = "", doc_type: str = "", tag: str = "",
                   paper_id: str = "", user=Depends(current_user)):
    return documents.list_documents(
        user["id"], q=q.strip() or None, folder=folder.strip() or None,
        doc_type=doc_type.strip() or None, tag=tag.strip() or None,
        paper_id=paper_id.strip() or None)


@api.get("/documents/facets")
def document_facets(user=Depends(current_user)):
    return documents.facets(user["id"])


@api.post("/documents")
def upload_document(body: UploadIn, user=Depends(current_user)):
    content = _decode_upload(body.content_b64)
    try:
        return documents.create_document(
            user["id"], body.filename, content, title=body.title,
            folder=body.folder, doc_type=body.doc_type, tags=body.tags,
            notes=body.notes, paper_id=body.paper_id, actor=user["username"])
    except documents.DuplicateDocument as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except storage.UploadError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.post("/documents/{doc_id}/versions")
def upload_version(doc_id: str, body: VersionUploadIn, user=Depends(current_user)):
    content = _decode_upload(body.content_b64)
    try:
        return documents.new_version(user["id"], doc_id, body.filename, content,
                                     note=body.note, actor=user["username"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Document not found")
    except storage.UploadError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.get("/documents/{doc_id}")
def get_document(doc_id: str, user=Depends(current_user)):
    doc = documents.get_document(user["id"], doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@api.patch("/documents/{doc_id}")
def update_document(doc_id: str, patch: DocumentUpdateIn, user=Depends(current_user)):
    try:
        return documents.update_document(user["id"], doc_id,
                                         patch.model_dump(exclude_unset=True))
    except KeyError:
        raise HTTPException(status_code=404, detail="Document not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.delete("/documents/{doc_id}")
def delete_document(doc_id: str, user=Depends(current_user)):
    if not documents.delete_document(user["id"], doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"deleted": True}


@api.get("/documents/{doc_id}/download")
def download_document(doc_id: str, version: int = 0, user=Depends(current_user)):
    try:
        v = documents.storage_for(user["id"], doc_id, version or None)
    except KeyError:
        raise HTTPException(status_code=404, detail="Document or version not found")
    path = storage.path_for(v["storage_name"])
    if not path:
        raise HTTPException(status_code=404, detail="Stored file is missing from disk")
    return FileResponse(path, media_type=v["mime_type"] or "application/octet-stream",
                        filename=v["filename"])


# ---------- verified external sources (Phase 3) ----------

def _run_source(paper_id: str, doi: str, source: str, fetch):
    """Call one adapter; record the result; never invent data on failure."""
    try:
        data = fetch()
    except source_base.SourceError as exc:
        return {"status": "unavailable", "error": str(exc)}
    if not data:
        return {"status": "not_found"}
    retrieved = db.record_source(paper_id, source, doi, data)
    return {"status": "ok", "data": data, "retrieved_at": retrieved}


@api.post("/papers/{paper_id}/verify")
def verify_paper(paper_id: str):
    """Fetch the official record for the paper's DOI from Crossref and
    OpenAlex, plus its indexed reference list. Only the DOI is transmitted —
    uploaded documents never leave this machine. Results are stored with
    source + retrieval date; failures are reported honestly."""
    paper = _require_paper(paper_id)
    doi = source_base.clean_doi(paper["doi"])
    if not doi:
        raise HTTPException(status_code=422,
                            detail="Add a DOI to this paper first — verification "
                                   "fetches the official record for that DOI")
    result = {"paper_id": paper_id, "doi": doi, "retrieved_at": None}

    result["crossref"] = _run_source(paper_id, doi, "crossref",
                                     lambda: crossref.fetch_work_by_doi(doi))
    result["openalex"] = _run_source(paper_id, doi, "openalex",
                                     lambda: openalex.fetch_work_by_doi(doi))
    for key in ("crossref", "openalex"):
        if result[key]["status"] == "ok":
            result["retrieved_at"] = result[key]["retrieved_at"]
            break

    # reference list (OpenAlex-indexed), replaces any previous list
    refs_meta = {"status": "skipped", "count": 0}
    if result["openalex"]["status"] == "ok":
        oa_ids = result["openalex"]["data"].get("referenced_works") or []
        try:
            refs = openalex.fetch_referenced_works(oa_ids)
            db.replace_references(paper_id, refs, "openalex",
                                  result["openalex"]["retrieved_at"])
            refs_meta = {"status": "ok", "count": len(refs),
                         "retrieved_at": result["openalex"]["retrieved_at"]}
        except source_base.SourceError as exc:
            refs_meta = {"status": "unavailable", "count": 0, "error": str(exc)}
    result["references"] = refs_meta

    # DOAJ journal check when we have an ISSN from either source
    issn = ""
    if result["crossref"]["status"] == "ok":
        issn = (result["crossref"]["data"].get("issn") or "").split(",")[0].strip()
    elif result["openalex"]["status"] == "ok":
        issn = (result["openalex"]["data"].get("source_issn") or "").strip()
    if issn:
        result["doaj"] = _run_source(paper_id, issn, "doaj",
                                     lambda: doaj.journal_by_issn(issn))
    return result


@api.get("/papers/{paper_id}/references")
def paper_references(paper_id: str):
    _require_paper(paper_id)
    return {"references": db.get_references(paper_id)}


@api.post("/papers/{paper_id}/recommend-journals")
def recommend_journals(paper_id: str, body: Optional[RecommendIn] = None):
    """Rank candidate journals for a paper (Phase 3 part 2).

    Transmits only locally-derived salient terms — never the manuscript.
    Stores one run per paper (re-run replaces it). Scoring is a lexical
    match estimate, clearly labelled in the UI; never an acceptance
    prediction."""
    paper = _require_paper(paper_id)
    extra = (body.extra_text if body else "") or ""
    try:
        result = journals.recommend(paper, extra_text=extra)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    db.save_recommendations(paper_id, result["terms"], result)
    return result


@api.get("/papers/{paper_id}/recommendations")
def get_recommendations(paper_id: str):
    _require_paper(paper_id)
    return {"recommendation": db.get_recommendations(paper_id)}


# ---------- researcher portfolio ----------

@api.get("/portfolio")
def portfolio(user=Depends(current_user)):
    """Aggregates the signed-in researcher's real records for a
    presentation-ready portfolio. Externally verified numbers are labelled;
    when nothing is verified, citations are reported as unavailable — never 0."""
    papers = db.list_papers()
    s = db.summary()
    citations = db.verified_citation_sum()
    return {
        "user": user,
        "stats": {"total": s["total_papers"],
                  "preparing": s["buckets"]["preparing"],
                  "in_pipeline": s["buckets"]["submitted"] + s["buckets"]["revision"],
                  "decided": s["buckets"]["decided"],
                  "published": s["buckets"]["published"]},
        "verified": {"papers_with_doi":
                     sum(1 for p in papers if (p["doi"] or "").strip()),
                     "papers_verified": db.verified_paper_count(),
                     "citations_total": citations},
        "papers": papers[:25],
        "activity": s["recent_activity"],
        "deadlines": s["upcoming_deadlines"],
        "documents": documents.stats_for_user(user["id"]),
    }


# ---------- demonstration data (always labelled, never mixed silently) ----------

@api.post("/demo/load")
def demo_load():
    return {"loaded": db.demo_load()}


@api.post("/demo/clear")
def demo_clear():
    return {"cleared": db.demo_clear()}


app.include_router(api)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
