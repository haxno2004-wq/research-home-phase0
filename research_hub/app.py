"""Researca — FastAPI application (UI shell + JSON API).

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
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from research_hub import (account, auth, db, documents, extract, homefeed,
                          integrity, journals, literature, orcid, sentinel,
                          similarity, storage, submissions, textstore, writing,
                          billing)
from research_hub.sources import base as source_base
from research_hub.sources import crossref, doaj, openalex

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Researca", version="0.10.0")
db.init_db()
APP_STARTED_AT = time.time()

# Only a trusted reverse proxy may supply the client address. Set
# RH_TRUST_PROXY=1 on the VPS where nginx overwrites X-Forwarded-For.
TRUST_PROXY = os.environ.get("RH_TRUST_PROXY", "").strip().lower() in (
    "1", "true", "yes", "on")

CSRF_EXEMPT = frozenset({
    "/api/auth/setup", "/api/auth/login", "/api/auth/register",
})

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; "
        "frame-ancestors 'none'"),
}


def current_user(request: Request):
    """Session dependency — 401 unless a valid, unexpired cookie is present."""
    user = auth.session_user(request.cookies.get(auth.SESSION_COOKIE, ""))
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def current_admin(user=Depends(current_user)):
    if not user.get("is_admin"):
        raise HTTPException(status_code=403,
                            detail="Administrator access required")
    return user


def _is_https(request: Request) -> bool:
    forwarded = (request.headers.get("x-forwarded-proto") or "").lower()
    return request.url.scheme == "https" or (
        TRUST_PROXY and forwarded.split(",")[0].strip() == "https")


def _client_ip(request: Request) -> str:
    if TRUST_PROXY:
        forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0]
        if forwarded.strip():
            return forwarded.strip()[:100]
    return (request.client.host if request.client else "") or ""


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    """Security headers + double-submit CSRF for state-changing API calls."""
    method = request.method.upper()
    path = request.url.path
    has_session = bool(request.cookies.get(auth.SESSION_COOKIE, ""))
    if (has_session and method in ("POST", "PUT", "PATCH", "DELETE")
            and path.startswith("/api/") and path not in CSRF_EXEMPT):
        if not auth.csrf_matches(request.cookies.get(auth.CSRF_COOKIE, ""),
                                 request.headers.get("x-csrf-token", "")):
            return JSONResponse(
                {"detail": "CSRF token missing or invalid — reload the page and try again"},
                status_code=403)
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    if _is_https(request):
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if not request.cookies.get(auth.CSRF_COOKIE):
        response.set_cookie(
            auth.CSRF_COOKIE, auth.new_csrf_token(),
            max_age=auth.SESSION_TTL_DAYS * 86400,
            httponly=False, samesite="lax", path="/", secure=_is_https(request))
    return response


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


class RegisterIn(BaseModel):
    code: str
    username: str
    password: str
    display_name: str = ""
    email: str = ""


class InviteIn(BaseModel):
    days: int = auth.INVITE_TTL_DAYS
    note: str = ""


class RoleIn(BaseModel):
    is_admin: bool


class ResetPasswordIn(BaseModel):
    new_password: str = ""


class AccountDeleteIn(BaseModel):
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


class LitSearchIn(BaseModel):
    query: str
    limit: int = 10


class LitSaveIn(BaseModel):
    title: str
    authors: str = ""
    year: Optional[int] = None
    venue: str = ""
    doi: str = ""
    abstract: str = ""
    url: str = ""
    source: str = "manual"
    external_id: str = ""
    retrieved_at: str = ""
    tags: str = ""
    notes: str = ""
    paper_id: str = ""


class LitUpdateIn(BaseModel):
    tags: Optional[str] = None
    notes: Optional[str] = None
    paper_id: Optional[str] = None


class MatrixIn(BaseModel):
    title: str
    columns: Optional[list] = None


class MatrixUpdateIn(BaseModel):
    title: Optional[str] = None
    columns: Optional[list] = None


class RowIn(BaseModel):
    source_id: str = ""
    label: str = ""


class RowUpdateIn(BaseModel):
    values: dict


class SimilarityIn(BaseModel):
    document_id: str
    target_ids: list


class DeclarationIn(BaseModel):
    statement: str
    ai_used: bool = False
    tools: str = ""
    scope: str = ""


class SubmissionPackIn(BaseModel):
    journal_name: str
    checklist: list = []
    include_declaration: bool = False
    cover_letter: str = ""


class SubmissionPreviewIn(BaseModel):
    journal_name: str = ""
    checklist: list = []
    include_declaration: bool = False


class BillingCheckoutIn(BaseModel):
    provider: str = "razorpay"
    plan_id: str
    amount: int
    currency: str = "INR"


class BillingRefundIn(BaseModel):
    payment_order_id: str
    amount: int
    reason: str = ""


class WritingIn(BaseModel):
    text: str = ""
    document_id: str = ""


class FollowIn(BaseModel):
    openalex_id: str
    display_name: str
    orcid: str = ""
    institution: str = ""


class OrcidImportIn(BaseModel):
    consent: bool = False
    orcid: str = ""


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


def _set_session_cookie(response: Response, token: str, secure: bool = False):
    response.set_cookie(
        auth.SESSION_COOKIE, token,
        max_age=auth.SESSION_TTL_DAYS * 86400,
        httponly=True, samesite="lax", path="/", secure=secure,
    )  # Secure is on automatically when the request arrived over HTTPS.


# ---------- auth endpoints (public) ----------

@app.get("/api/auth/state")
def auth_state(request: Request):
    user = auth.session_user(request.cookies.get(auth.SESSION_COOKIE, ""))
    return {"setup_required": auth.count_users() == 0,
            "authenticated": user is not None,
            "user": auth.public_user(user) if user else None}


@app.post("/api/auth/setup")
def auth_setup(body: SetupIn, request: Request, response: Response):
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
    _set_session_cookie(response, token, secure=_is_https(request))
    auth.record_audit(auth.public_user(user), "admin.setup",
                      target=user["username"], ip=_client_ip(request))
    return {"user": auth.public_user(user)}


@app.post("/api/auth/login")
def auth_login(body: LoginIn, request: Request, response: Response):
    ip = _client_ip(request)
    identifier = (body.username or "").strip()
    if auth.login_blocked(identifier, ip):
        raise HTTPException(
            status_code=429,
            detail="Too many failed sign-in attempts. Try again in 15 minutes.")
    user = auth.get_user_by_login(identifier)
    if not user or not auth.verify_password(body.password, user["password_hash"]):
        auth.record_login_failure(identifier, ip)
        raise HTTPException(status_code=401, detail="Incorrect username/email or password")
    auth.clear_login_failures(identifier, ip)
    auth.purge_expired()
    token, _ = auth.create_session(user["id"])
    _set_session_cookie(response, token, secure=_is_https(request))
    return {"user": auth.public_user(user)}


@app.post("/api/auth/register")
def auth_register(body: RegisterIn, request: Request, response: Response):
    """Invite-only registration. Codes are one-time, hashed at rest and expire."""
    ip = _client_ip(request)
    if auth.register_blocked(ip):
        raise HTTPException(
            status_code=429,
            detail="Too many registration attempts. Try again later.")
    try:
        user = auth.register_with_invite(
            body.code, body.username, body.password,
            body.display_name.strip(), body.email.strip())
    except auth.InviteInvalid as exc:
        auth.record_register_attempt(ip)
        raise HTTPException(status_code=422, detail=str(exc))
    except auth.UsernameTaken as exc:
        auth.record_register_attempt(ip)
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        auth.record_register_attempt(ip)
        raise HTTPException(status_code=422, detail=str(exc))
    auth.clear_register_attempts(ip)
    auth.purge_expired()
    token, _ = auth.create_session(user["id"])
    _set_session_cookie(response, token, secure=_is_https(request))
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


# ---------- Phase 7: account data controls ----------

@api.get("/account/export")
def account_export(user=Depends(current_user)):
    """Download a ZIP with data.json plus every stored document version.

    Generated on this machine and returned only to the signed-in owner.
    """
    data = account.export_zip(user["id"])
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    filename = f"researca-{user['username']}-{stamp}.zip"
    return Response(data, media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Cache-Control": "no-store"})


@api.post("/account/delete")
def account_delete(body: AccountDeleteIn, request: Request, response: Response,
                   user=Depends(current_user)):
    """Irreversibly delete this account and its research data.

    The current password is required; the last administrator cannot be
    deleted while other accounts exist. Admin audit entries are retained as
    security records (they contain no manuscript content).
    """
    try:
        result = account.delete_account(user, body.password)
    except PermissionError:
        raise HTTPException(status_code=403, detail="Password is incorrect")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    response.delete_cookie(auth.SESSION_COOKIE, path="/")
    return result


# ---------- Phase 7: administrator console ----------

@api.get("/admin/users")
def admin_users(admin=Depends(current_admin)):
    users = auth.list_users()
    return {"users": users,
            "admins": sum(1 for u in users if u.get("is_admin")),
            "total": len(users)}


@api.patch("/admin/users/{user_id}/role")
def admin_set_role(user_id: str, body: RoleIn, request: Request,
                   admin=Depends(current_admin)):
    target = auth.get_user(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target["id"] == admin["id"] and not body.is_admin:
        raise HTTPException(status_code=422,
                            detail="You cannot remove your own administrator role")
    if target.get("is_admin") and not body.is_admin and auth.count_admins() <= 1:
        raise HTTPException(status_code=422,
                            detail="At least one administrator must remain")
    updated = auth.set_admin(user_id, body.is_admin)
    auth.record_audit(admin, "user.role",
                      target=target["username"],
                      detail="administrator" if body.is_admin else "researcher",
                      ip=_client_ip(request))
    return {"user": updated}


@api.post("/admin/users/{user_id}/reset-password")
def admin_reset_password(user_id: str, body: ResetPasswordIn, request: Request,
                         admin=Depends(current_admin)):
    try:
        result = auth.reset_password(user_id, body.new_password)
    except KeyError:
        raise HTTPException(status_code=404, detail="User not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    target = auth.get_user(user_id)
    auth.record_audit(
        admin, "user.password_reset", target=target["username"],
        detail="temporary password generated" if result["generated"]
        else "password set by administrator",
        ip=_client_ip(request))
    return result


@api.get("/admin/invites")
def admin_invites(admin=Depends(current_admin)):
    return {"invites": auth.list_invites(), "ttl_days": auth.INVITE_TTL_DAYS}


@api.post("/admin/invites")
def admin_create_invite(body: InviteIn, request: Request,
                        admin=Depends(current_admin)):
    try:
        invite = auth.create_invite(admin["id"], body.days, body.note)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    auth.record_audit(admin, "invite.create", target=invite["id"],
                      detail=f"expires {invite['expires_at']}",
                      ip=_client_ip(request))
    return invite


@api.post("/admin/invites/{invite_id}/revoke")
def admin_revoke_invite(invite_id: str, request: Request,
                        admin=Depends(current_admin)):
    if not auth.revoke_invite(invite_id):
        raise HTTPException(status_code=404,
                            detail="Invite not found or already used/revoked")
    auth.record_audit(admin, "invite.revoke", target=invite_id,
                      ip=_client_ip(request))
    return {"revoked": True}


@api.get("/admin/audit")
def admin_audit(limit: int = 100, admin=Depends(current_admin)):
    return {"entries": auth.list_audit(limit)}


# ---------- shell ----------

@app.get("/healthz", include_in_schema=False)
def healthz():
    """Minimal unauthenticated health probe for the local watchdog.

    Exposes no user data, file paths, tokens or counts.
    """
    payload = sentinel.health_payload(
        version=app.version, db_path=db.DB_PATH, started_at=APP_STARTED_AT)
    code = 200 if payload["status"] == "ok" else 503
    return JSONResponse(payload, status_code=code, headers={
        "Cache-Control": "no-store"})


def _asset_version() -> str:
    """Cache-buster: newest mtime among the static assets, so any file edit
    automatically invalidates browser caches."""
    stamps = []
    for name in ("index.html", "app.js", "style.css"):
        try:
            stamps.append((STATIC_DIR / name).stat().st_mtime_ns)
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
def summary(user=Depends(current_user)):
    return db.summary(user["id"])


@api.get("/sentinel/status")
def sentinel_status():
    """Read-only watchdog status. Never triggers a check or a restart."""
    return sentinel.status_report()


# ---------- papers ----------

@api.get("/papers")
def list_papers(status: str = "", q: str = "", user=Depends(current_user)):
    return db.list_papers(user["id"], status=status or None,
                          q=q.strip() or None)


@api.post("/papers")
def create_paper(paper: PaperIn, user=Depends(current_user)):
    try:
        return db.create_paper(paper.model_dump(), user_id=user["id"],
                               actor=user["username"])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


def _require_paper(paper_id: str, user):
    paper = db.get_paper(paper_id, user["id"])
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@api.get("/papers/{paper_id}")
def get_paper(paper_id: str, user=Depends(current_user)):
    paper = _require_paper(paper_id, user)
    paper["sources"] = db.get_sources(paper_id, user["id"])
    return paper


@api.patch("/papers/{paper_id}")
def update_paper(paper_id: str, patch: PaperUpdate, user=Depends(current_user)):
    _require_paper(paper_id, user)
    try:
        return db.update_paper(paper_id, patch.model_dump(exclude_unset=True),
                               actor=user["username"], user_id=user["id"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.post("/papers/{paper_id}/status")
def change_status(paper_id: str, body: StatusIn, user=Depends(current_user)):
    """The authenticated user is always the recorded actor — the client cannot
    forge attribution."""
    _require_paper(paper_id, user)
    try:
        return db.change_status(paper_id, body.status, body.note,
                                user["username"], user_id=user["id"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.delete("/papers/{paper_id}")
def delete_paper(paper_id: str, user=Depends(current_user)):
    if not db.delete_paper(paper_id, user["id"]):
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
def verify_paper(paper_id: str, user=Depends(current_user)):
    """Fetch the official record for the paper's DOI from Crossref and
    OpenAlex, plus its indexed reference list. Only the DOI is transmitted —
    uploaded documents never leave this machine. Results are stored with
    source + retrieval date; failures are reported honestly."""
    paper = _require_paper(paper_id, user)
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
def paper_references(paper_id: str, user=Depends(current_user)):
    _require_paper(paper_id, user)
    return {"references": db.get_references(paper_id, user["id"])}


@api.get("/papers/{paper_id}/network")
def paper_network(paper_id: str, user=Depends(current_user)):
    """One-hop citation network from stored OpenAlex metadata.

    Edges are created only from stored `referenced_works` and OpenAlex
    `cites:<oa_id>` results. A provider failure returns a partial response
    with section errors; it never invents a node or an edge.
    """
    _require_paper(paper_id, user)
    try:
        return literature.network(user["id"], paper_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")


@api.post("/papers/{paper_id}/recommend-journals")
def recommend_journals(paper_id: str, body: Optional[RecommendIn] = None,
                       user=Depends(current_user)):
    """Rank candidate journals for a paper (Phase 3 part 2).

    Transmits only locally-derived salient terms — never the manuscript.
    Stores one run per paper (re-run replaces it). Scoring is a lexical
    match estimate, clearly labelled in the UI; never an acceptance
    prediction."""
    paper = _require_paper(paper_id, user)
    extra = (body.extra_text if body else "") or ""
    try:
        result = journals.recommend(paper, extra_text=extra)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    db.save_recommendations(paper_id, result["terms"], result)
    return result


@api.get("/papers/{paper_id}/recommendations")
def get_recommendations(paper_id: str, user=Depends(current_user)):
    _require_paper(paper_id, user)
    return {"recommendation": db.get_recommendations(paper_id, user["id"])}


# ---------- Phase 4b: local extraction + writing report ----------

def _require_document(user, doc_id: str):
    doc = documents.get_document(user["id"], doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@api.post("/documents/{doc_id}/extract")
def extract_document_text(doc_id: str, user=Depends(current_user)):
    """Extract text locally from the document's current version. The file is
    read from private storage and never transmitted anywhere."""
    _require_document(user, doc_id)
    version = documents.storage_for(user["id"], doc_id)
    path = storage.path_for(version["storage_name"])
    if not path:
        raise HTTPException(status_code=404,
                            detail="The stored file is missing — upload a new version")
    try:
        result = extract.extract_document(version["filename"], path.read_bytes())
    except extract.ExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    stored = textstore.save_extraction(user["id"], doc_id, result, user["username"])
    return {
        "ok": True, "document_id": doc_id, "method": result["method"],
        "char_count": result["char_count"],
        "paragraph_count": len(result["paragraphs"]),
        "warnings": result["warnings"], "encoding": result["encoding"],
        "preview": result["text"][:1200],
        "preview_truncated": result["char_count"] > 1200,
        "extracted_at": stored["created_at"], "version": stored["version"],
    }


@api.get("/documents/{doc_id}/text")
def document_text(doc_id: str, user=Depends(current_user)):
    _require_document(user, doc_id)
    ext = textstore.get_extraction(user["id"], doc_id)
    if not ext:
        raise HTTPException(status_code=404,
                            detail="No extracted text for the current version yet")
    return ext


@api.get("/lit/extraction-status")
def extraction_status(user=Depends(current_user)):
    return {"documents": textstore.list_status(user["id"])}


@api.post("/writing/report")
def writing_report(body: WritingIn, user=Depends(current_user)):
    """Deterministic writing-quality indicators. Never rewrites text."""
    if body.document_id:
        _require_document(user, body.document_id)
        ext = textstore.get_extraction(user["id"], body.document_id)
        if not ext:
            raise HTTPException(
                status_code=422,
                detail="Extract the document text first (Documents → Extract text)")
        text = ext["text"]
        source = {"kind": "document", "id": body.document_id,
                  "title": ext["document_title"], "version": ext["document_version"]}
    else:
        text = body.text or ""
        source = {"kind": "pasted", "id": "", "title": "", "version": None}
    try:
        result = writing.analyze(text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    result["source"] = source
    return result


# ---------- Phase 4b: literature discovery + saved library ----------

@api.post("/lit/search")
def lit_search(body: LitSearchIn, user=Depends(current_user)):
    """Search Crossref + OpenAlex. Only the search phrase is transmitted;
    results are cached locally for 24 h and capped per user per day."""
    try:
        return literature.search(user["id"], body.query, body.limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.get("/lit/usage")
def lit_usage(user=Depends(current_user)):
    return {"usage": literature.usage(user["id"]),
            "cache_hours": literature.CACHE_HOURS}


@api.get("/lit/library")
def lit_library(q: str = "", paper_id: str = "", user=Depends(current_user)):
    return {"items": literature.list_items(user["id"], q=q.strip(),
                                           paper_id=paper_id)}


@api.post("/lit/library")
def lit_save(body: LitSaveIn, user=Depends(current_user)):
    try:
        item = literature.save_item(user["id"], body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return item


@api.patch("/lit/library/{item_id}")
def lit_update(item_id: str, body: LitUpdateIn, user=Depends(current_user)):
    try:
        return literature.update_item(item_id, body.model_dump(exclude_unset=True),
                                      user["id"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Saved source not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.delete("/lit/library/{item_id}")
def lit_delete(item_id: str, user=Depends(current_user)):
    if not literature.delete_item(item_id, user["id"]):
        raise HTTPException(status_code=404, detail="Saved source not found")
    return {"deleted": True}


# ---------- Phase 4c: research home feed + private follows ----------

@api.get("/feed")
def research_feed(user=Depends(current_user)):
    return homefeed.latest(user)


@api.post("/feed/refresh")
def research_feed_refresh(user=Depends(current_user)):
    return homefeed.latest(user, refresh=True)


@api.get("/feed/following")
def research_feed_following(user=Depends(current_user)):
    return homefeed.following(user)


@api.post("/feed/following/refresh")
def research_feed_following_refresh(user=Depends(current_user)):
    return homefeed.following(user, refresh=True)


@api.get("/feed/follows")
def research_feed_follows(user=Depends(current_user)):
    return {"follows": homefeed.list_follows(user["id"]),
            "limit": homefeed.MAX_FOLLOWS}


@api.post("/feed/follows")
def research_feed_follow(body: FollowIn, user=Depends(current_user)):
    try:
        return homefeed.follow(user, body.openalex_id, body.display_name,
                               body.orcid, body.institution)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.delete("/feed/follows/{follow_id}")
def research_feed_unfollow(follow_id: str, user=Depends(current_user)):
    if not homefeed.unfollow(user["id"], follow_id):
        raise HTTPException(status_code=404, detail="Follow not found")
    return {"deleted": True}


# ---------- Phase 4b: comparison matrices ----------

@api.get("/comparisons")
def comparison_list(user=Depends(current_user)):
    return {"matrices": literature.list_matrices(user["id"])}


@api.post("/comparisons")
def comparison_create(body: MatrixIn, user=Depends(current_user)):
    try:
        return literature.create_matrix(body.title, body.columns,
                                        user["username"], user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.get("/comparisons/{matrix_id}")
def comparison_get(matrix_id: str, user=Depends(current_user)):
    matrix = literature.get_matrix(matrix_id, user["id"])
    if not matrix:
        raise HTTPException(status_code=404, detail="Matrix not found")
    return matrix


@api.patch("/comparisons/{matrix_id}")
def comparison_update(matrix_id: str, body: MatrixUpdateIn,
                      user=Depends(current_user)):
    try:
        return literature.update_matrix(matrix_id, body.title, body.columns,
                                        user["id"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Matrix not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.delete("/comparisons/{matrix_id}")
def comparison_delete(matrix_id: str, user=Depends(current_user)):
    if not literature.delete_matrix(matrix_id, user["id"]):
        raise HTTPException(status_code=404, detail="Matrix not found")
    return {"deleted": True}


@api.post("/comparisons/{matrix_id}/rows")
def comparison_add_row(matrix_id: str, body: RowIn, user=Depends(current_user)):
    try:
        return literature.add_row(matrix_id, body.source_id, body.label,
                                  user["id"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Matrix not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.patch("/comparisons/rows/{row_id}")
def comparison_update_row(row_id: str, body: RowUpdateIn,
                          user=Depends(current_user)):
    try:
        return literature.update_row(row_id, body.values, user["id"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Row not found")


@api.delete("/comparisons/rows/{row_id}")
def comparison_delete_row(row_id: str, user=Depends(current_user)):
    if not literature.delete_row(row_id, user["id"]):
        raise HTTPException(status_code=404, detail="Row not found")
    return {"deleted": True}


# ---------- Phase 4b: local similarity + authorship declaration ----------

@api.post("/similarity/run")
def similarity_run(body: SimilarityIn, user=Depends(current_user)):
    """Compare one document against selected library documents — locally only."""
    try:
        return similarity.run(user["id"], body.document_id, body.target_ids,
                              user["username"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Document not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.get("/similarity/{doc_id}")
def similarity_result(doc_id: str, user=Depends(current_user)):
    if not documents.get_document(user["id"], doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"latest": similarity.latest(user["id"], doc_id),
            "history": similarity.history(doc_id, user_id=user["id"])}


@api.get("/papers/{paper_id}/declaration")
def get_declaration(paper_id: str, user=Depends(current_user)):
    _require_paper(paper_id, user)
    return {"latest": integrity.latest_for_paper(paper_id, user["id"]),
            "history": integrity.history_for_paper(paper_id, user_id=user["id"])}


@api.post("/papers/{paper_id}/declaration")
def create_declaration(paper_id: str, body: DeclarationIn,
                       user=Depends(current_user)):
    _require_paper(paper_id, user)
    try:
        return integrity.create_declaration(
            paper_id, body.statement, body.ai_used, body.tools, body.scope,
            user["username"], user_id=user["id"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


# ---------- Phase 6: submission workspace ----------

@api.get("/papers/{paper_id}/submission-pack")
def get_submission_pack(paper_id: str, user=Depends(current_user)):
    paper = _require_paper(paper_id, user)
    return {
        "paper": {key: paper.get(key) for key in (
            "id", "title", "authors", "abstract", "keywords", "journal_name",
            "status", "submission_date", "is_demo")},
        "pack": submissions.latest_for_paper(paper_id, user["id"]),
        "history": submissions.history_for_paper(paper_id, user_id=user["id"]),
        "journal_options": submissions.journal_options(paper_id, user["id"]),
        "declaration": integrity.latest_for_paper(paper_id, user["id"]),
        "profile": {
            "display_name": user.get("display_name", ""),
            "affiliation": user.get("affiliation", ""),
            "email": user.get("email", ""),
        },
    }


@api.post("/papers/{paper_id}/submission-pack/preview")
def preview_submission_pack(paper_id: str, body: SubmissionPreviewIn,
                            user=Depends(current_user)):
    _require_paper(paper_id, user)
    try:
        return submissions.preview(paper_id, body.journal_name, user,
                                   body.checklist, body.include_declaration)
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")


@api.post("/papers/{paper_id}/submission-pack")
def save_submission_pack(paper_id: str, body: SubmissionPackIn,
                         user=Depends(current_user)):
    _require_paper(paper_id, user)
    try:
        return submissions.save_draft(
            paper_id, body.journal_name, user, body.checklist,
            body.include_declaration, body.cover_letter)
    except KeyError:
        raise HTTPException(status_code=404, detail="Paper not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.post("/papers/{paper_id}/submission-pack/approve")
def approve_submission_pack(paper_id: str, user=Depends(current_user)):
    _require_paper(paper_id, user)
    try:
        return submissions.approve(paper_id, user)
    except KeyError as exc:
        detail = str(exc.args[0]) if exc.args else "No submission pack"
        raise HTTPException(status_code=404, detail=detail)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.post("/papers/{paper_id}/submission-pack/submit")
def submit_submission_pack(paper_id: str, user=Depends(current_user)):
    _require_paper(paper_id, user)
    try:
        return submissions.mark_submitted(paper_id, user)
    except KeyError as exc:
        detail = str(exc.args[0]) if exc.args else "No submission pack"
        raise HTTPException(status_code=404, detail=detail)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@api.get("/papers/{paper_id}/submission-pack/export")
def export_submission_pack(paper_id: str, user=Depends(current_user)):
    paper = _require_paper(paper_id, user)
    pack = submissions.latest_for_paper(paper_id, user["id"])
    if not pack:
        raise HTTPException(status_code=404, detail="No submission pack yet")
    text = submissions.export_text(pack, paper)
    filename = f"submission-pack-{paper_id}.txt"
    return Response(text, media_type="text/plain; charset=utf-8",
                    headers={"Content-Disposition":
                             f'attachment; filename="{filename}"'})


@api.get("/papers/{paper_id}/export-pdf")
def export_paper_pdf(paper_id: str, user=Depends(current_user)):
    """Return paper data formatted for client-side print-to-PDF.
    The actual PDF is generated by the browser's print engine; this endpoint
    supplies the paper data in a print-friendly structure."""
    paper = db.get_paper(paper_id, user["id"])
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    # Per-user scoping: only return papers owned by the authenticated user
    if paper.get("user_id") and paper["user_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Not your paper")
    return {
        "paper": paper,
        "exported_at": db._now() if hasattr(db, "_now") else "",
        "title": f"Researca - {paper.get('title', 'Untitled')}",
    }


# ---------- billing and payment gateway ----------

@api.post("/billing/checkout")
def billing_checkout(body: BillingCheckoutIn, user=Depends(current_user)):
    """Create a payment order for a plan."""
    provider_name = body.provider or os.environ.get(
        "RH_PAYMENT_PROVIDER", "razorpay")
    plan_id = body.plan_id
    amount = body.amount
    currency = body.currency or "INR"

    order = billing.create_order(user, provider_name, plan_id, amount, currency)
    return order


@api.get("/billing/status/{order_id}")
def billing_status(order_id: str, user=Depends(current_user)):
    """Get payment order status."""
    order = billing.get_order(order_id, user)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@api.get("/billing/history")
def billing_history(user=Depends(current_user),
                    limit: int = 50):
    """Get payment order history for the user."""
    return billing.list_orders(user, limit)


@api.get("/billing/subscription")
def billing_subscription(user=Depends(current_user)):
    """Get the user's active subscription."""
    sub = billing.get_subscription(user)
    if not sub:
        return {"subscription": None}
    return {"subscription": sub}


@api.post("/billing/subscription/cancel")
def billing_cancel_subscription(user=Depends(current_user)):
    """Cancel the user's active subscription."""
    sub = billing.cancel_subscription(user)
    if not sub:
        raise HTTPException(status_code=404, detail="No active subscription")
    return {"subscription": sub}


@api.post("/billing/webhooks/{provider_name}")
async def billing_webhook(provider_name: str, request: Request):
    """Handle webhook from payment provider."""
    body = await request.body()
    result = billing.handle_webhook(provider_name, body, dict(request.headers))
    if result is None:
        raise HTTPException(status_code=400, detail="Invalid webhook signature")
    return result


@api.get("/billing/refunds")
def billing_refunds(user=Depends(current_user)):
    """List refund records for the user."""
    return billing.list_refunds(user)


@api.post("/billing/refunds")
def billing_refund(body: BillingRefundIn, user=Depends(current_user)):
    """Create a refund for a payment order."""
    refund = billing.refund(user, body.payment_order_id,
                            body.amount, body.reason)
    if not refund:
        raise HTTPException(status_code=404, detail="Order not found")
    return refund


# ---------- researcher portfolio ----------

@api.get("/portfolio")
def portfolio(user=Depends(current_user)):
    """Aggregates the signed-in researcher's real records for a
    presentation-ready portfolio. Externally verified numbers are labelled;
    when nothing is verified, citations are reported as unavailable - never 0."""
    papers = db.list_papers(user["id"])
    recent = papers[:25]
    source_map = db.source_names_for([p["id"] for p in recent])
    for paper in recent:
        paper["source_names"] = source_map.get(paper["id"], [])
    s = db.summary(user["id"])
    citations = db.verified_citation_sum(user["id"])
    orcid_enabled = orcid.import_enabled()
    return {
        "user": user,
        "stats": {"total": s["total_papers"],
                  "preparing": s["buckets"]["preparing"],
                  "in_pipeline": s["buckets"]["submitted"] + s["buckets"]["revision"],
                  "decided": s["buckets"]["decided"],
                  "published": s["buckets"]["published"]},
        "verified": {"papers_with_doi":
                     sum(1 for p in papers if (p["doi"] or "").strip()),
                     "papers_verified": db.verified_paper_count(user["id"]),
                     "citations_total": citations},
        "orcid_valid": bool(orcid.normalize_orcid(user.get("orcid") or "")),
        "orcid_import_enabled": orcid_enabled,
        "orcid_import_disabled_reason": (
            "" if orcid_enabled else orcid.disabled_message()),
        "orcid_import": db.latest_orcid_import(user["id"]),
        "papers": recent,
        "activity": s["recent_activity"],
        "deadlines": s["upcoming_deadlines"],
        "documents": documents.stats_for_user(user["id"]),
    }


@api.post("/orcid/import")
def orcid_import(body: OrcidImportIn, user=Depends(current_user)):
    """Import the user's public ORCID works after explicit consent.

    Only the ORCID iD is transmitted. Imported metadata keeps its source and
    retrieval date; missing authors stay blank. Provider failures are reported
    as unavailable, never replaced with placeholder publications. In paid mode
    the endpoint is refused before consent or any network call, because ORCID's
    public API licence is non-commercial."""
    if not orcid.import_enabled():
        raise HTTPException(status_code=403, detail=orcid.disabled_message())
    if not body.consent:
        raise HTTPException(
            status_code=400,
            detail="Explicit consent is required before importing public ORCID works")
    try:
        return orcid.import_works(user, body.orcid.strip())
    except orcid.InvalidOrcid as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except source_base.SourceError as exc:
        raise HTTPException(status_code=502, detail=f"ORCID unavailable - {exc}")


# ---------- demonstration data (always labelled, never mixed silently) ----------

@api.post("/demo/load")
def demo_load(user=Depends(current_user)):
    return {"loaded": db.demo_load(user["id"])}


@api.post("/demo/clear")
def demo_clear(user=Depends(current_user)):
    return {"cleared": db.demo_clear(user["id"])}


app.include_router(api)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
