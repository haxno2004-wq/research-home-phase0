"""Submission workspace (Phase 6).

Builds a submission pack from **stored metadata only**:

- journal facts come from the last stored journal-recommendation run
  (DOAJ/OpenAlex, with source + retrieval date);
- manuscript facts come from the paper record;
- user tasks are explicit toggles, never inferred;
- the cover letter template fills only stored fields;
- approval is a signed-in human action with actor + timestamp.

There are no AI calls, no invented journal facts and no acceptance claims.
Unknown values stay ``unknown`` and are labelled as such in the UI and export.
"""
import json
import uuid
from datetime import date, datetime, timezone

from research_hub import db, integrity

PACK_STATES = ("draft", "approved", "submitted")

STATUS_DONE = "done"
STATUS_TODO = "todo"
STATUS_UNKNOWN = "unknown"

PRE_SUBMISSION = {
    "idea", "literature_review", "manuscript_draft", "internal_review",
    "journal_selection", "preparing_submission",
}

USER_TASKS = [
    ("task_guidelines",
     "Manuscript formatted to the journal's author guidelines"),
    ("task_coauthors",
     "All co-authors have approved this submission"),
    ("task_references",
     "Reference list checked against the journal's style"),
    ("task_corresponding",
     "Corresponding author and contact details confirmed"),
]

_TASK_KEYS = {key for key, _label in USER_TASKS}


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _today() -> str:
    return date.today().isoformat()


def _loads(raw, fallback):
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return fallback
    return value if isinstance(value, type(fallback)) else fallback


def _norm(value) -> str:
    return " ".join(str(value or "").casefold().split()).strip(" .,;:")


def _bool_or_none(value):
    return value if isinstance(value, bool) else None


def journal_options(paper_id: str, user_id=None) -> list:
    """Journals from the stored recommendation run, deduplicated by title.

    Only fields the provider actually returned are included; absent fields
    stay empty/None and are rendered as unknown.
    """
    rec = db.get_recommendations(paper_id, user_id) or {}
    seen, out = set(), []
    for c in rec.get("candidates") or []:
        title = (c.get("title") or "").strip()
        if not title:
            continue
        # OpenAlex source search also returns conferences, workshops and
        # repositories. A submission pack is for journals only; when the
        # stored type is known and is not "journal", leave it out. Legacy
        # runs without a type are kept (we do not guess).
        ctype = (c.get("type") or "").strip().lower()
        if ctype and ctype != "journal":
            continue
        key = _norm(title)
        if key in seen:
            continue
        seen.add(key)
        weeks = c.get("publication_time_weeks")
        out.append({
            "title": title,
            "publisher": c.get("publisher") or "",
            "issn": c.get("issn") or c.get("eissn") or "",
            "license": c.get("license") or "",
            "apc": _bool_or_none(c.get("apc")),
            "review_process": c.get("review_process") or "",
            "publication_time_weeks": weeks if isinstance(weeks, (int, float)) else None,
            "is_in_doaj": _bool_or_none(c.get("is_in_doaj")),
            "url": c.get("url") or c.get("homepage") or "",
            "source": c.get("source") or "",
            "retrieved_at": c.get("retrieved_at") or rec.get("retrieved_at") or "",
        })
    return out


def journal_facts(paper_id: str, journal_name: str, user_id=None) -> dict:
    """Stored facts for one journal, or an all-unknown fact set."""
    name = (journal_name or "").strip()
    facts = {
        "journal_name": name,
        "publisher": "",
        "issn": "",
        "license": "",
        "apc": None,
        "review_process": "",
        "publication_time_weeks": None,
        "is_in_doaj": None,
        "url": "",
        "source": "",
        "retrieved_at": "",
    }
    if not name:
        return facts
    wanted = _norm(name)
    for option in journal_options(paper_id, user_id):
        if _norm(option["title"]) == wanted:
            facts.update(option)
            facts["journal_name"] = name
            return facts
    return facts


def _saved_tasks(items) -> dict:
    saved = {}
    for item in items or []:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key") or "")
        status = str(item.get("status") or "")
        if key in _TASK_KEYS and status in (STATUS_DONE, STATUS_TODO):
            saved[key] = status
    return saved


def build_checklist(paper: dict, facts: dict, declaration,
                    saved: dict | None = None) -> list:
    """Checklist with honest statuses.

    Journal facts are advisory: an unknown fact is never upgraded to done.
    Required items are only the journal selection, title, authors and the
    explicit user tasks; the approval gate blocks on those.
    """
    saved = saved or {}
    items = []

    def add(key, label, status, detail, source, required=False):
        items.append({
            "key": key,
            "label": label,
            "status": status,
            "detail": detail,
            "source": source,
            "required": bool(required),
        })

    journal = (facts.get("journal_name") or "").strip()
    add("journal", "Journal selected",
        STATUS_DONE if journal else STATUS_TODO,
        journal or "Choose a journal before approving",
        "journal", required=True)

    doaj = facts.get("is_in_doaj")
    add("doaj", "DOAJ listing",
        STATUS_DONE if doaj is not None else STATUS_UNKNOWN,
        "Listed in DOAJ" if doaj is True
        else "Not listed in DOAJ — confirm the journal's scope and terms"
        if doaj is False else "No DOAJ check stored for this journal",
        "journal")

    license_name = (facts.get("license") or "").strip()
    add("license", "Licence / copyright terms",
        STATUS_DONE if license_name else STATUS_UNKNOWN,
        license_name or "Not stored — check the journal's author guidelines",
        "journal")

    apc = facts.get("apc")
    add("apc", "Article processing charge",
        STATUS_DONE if apc is not None else STATUS_UNKNOWN,
        "No APC reported by DOAJ" if apc is False
        else "APC reported — confirm funding before submitting" if apc is True
        else "Not stored — check the journal's fees",
        "journal")

    review = (facts.get("review_process") or "").strip()
    add("review", "Review process",
        STATUS_DONE if review else STATUS_UNKNOWN,
        review or "Not stored",
        "journal")

    weeks = facts.get("publication_time_weeks")
    add("publication_time", "Expected publication time",
        STATUS_DONE if weeks is not None else STATUS_UNKNOWN,
        f"About {weeks} weeks (provider estimate)" if weeks is not None
        else "Not stored",
        "journal")

    title = (paper.get("title") or "").strip()
    add("title", "Manuscript title",
        STATUS_DONE if title else STATUS_TODO,
        "Recorded" if title else "Add a title to the paper",
        "paper", required=True)

    authors = (paper.get("authors") or "").strip()
    add("authors", "Author list",
        STATUS_DONE if authors else STATUS_TODO,
        "Recorded" if authors else "Add the author list to the paper",
        "paper", required=True)

    abstract = (paper.get("abstract") or "").strip()
    add("abstract", "Abstract",
        STATUS_DONE if abstract else STATUS_TODO,
        "Recorded" if abstract else "Not stored — many journals require one",
        "paper")

    keywords = (paper.get("keywords") or "").strip()
    add("keywords", "Keywords",
        STATUS_DONE if keywords else STATUS_TODO,
        "Recorded" if keywords else "Not stored — many journals require them",
        "paper")

    for key, label in USER_TASKS:
        add(key, label,
            saved.get(key, STATUS_TODO),
            "Your task — not inferred",
            "user", required=True)

    if declaration:
        add("declaration", "Authorship / AI-use declaration",
            STATUS_DONE,
            f"Recorded {declaration.get('created_at', '')} "
            f"by {declaration.get('created_by', '')} — optional: "
            "include it only if you opt in below".strip(),
            "declaration")
    else:
        add("declaration", "Authorship / AI-use declaration",
            STATUS_UNKNOWN,
            "Not recorded — required only if the journal asks",
            "declaration")

    return items


def build_cover_letter(paper: dict, user: dict, facts: dict,
                       declaration=None, include_declaration: bool = False) -> str:
    """Template with stored fields only — no praise, fit claims or metrics."""
    journal = (facts.get("journal_name") or "").strip()
    if not journal:
        return ""
    title = (paper.get("title") or "").strip()
    authors = (paper.get("authors") or "").strip()
    affiliation = (user.get("affiliation") or "").strip()
    email = (user.get("email") or "").strip()
    name = (user.get("display_name") or "").strip() or (user.get("username") or "").strip()

    lines = [date.today().strftime("%d %B %Y"), "", "Dear Editor,", ""]
    if authors:
        lines.append(
            f'Please consider the manuscript titled "{title}" by {authors} '
            f"for publication in {journal}.")
    else:
        lines.append(
            f'Please consider the manuscript titled "{title}" '
            f"for publication in {journal}.")

    if affiliation:
        lines += ["", f"The corresponding author is affiliated with {affiliation}."]

    if include_declaration and declaration:
        disclosure = (declaration.get("disclosure")
                      or declaration.get("statement") or "").strip()
        if disclosure:
            lines += ["", disclosure]

    if email:
        lines += ["", f"Correspondence: {email}."]

    lines += ["", "Sincerely,"]
    if name:
        lines.append(name)
    if affiliation:
        lines.append(affiliation)
    if email:
        lines.append(email)
    return "\n".join(lines).strip() + "\n"


def preview(paper_id: str, journal_name: str, user: dict, tasks=None,
            include_declaration: bool = False) -> dict:
    """Build facts, checklist and cover letter without saving anything."""
    user_id = user.get("id")
    paper = db.get_paper(paper_id, user_id)
    if not paper:
        raise KeyError(paper_id)
    facts = journal_facts(paper_id, journal_name, user_id)
    declaration = integrity.latest_for_paper(paper_id, user_id)
    checklist = build_checklist(paper, facts, declaration, _saved_tasks(tasks))
    letter = build_cover_letter(paper, user, facts, declaration,
                                include_declaration)
    return {"facts": facts, "checklist": checklist, "cover_letter": letter}


def _pub(row) -> dict:
    d = dict(row)
    d["facts"] = _loads(d.pop("journal_facts", "{}"), {})
    d["checklist"] = _loads(d.pop("checklist", "[]"), [])
    d["include_declaration"] = bool(d.get("include_declaration"))
    return d


def get_pack(pack_id: str, user_id=None):
    con = db.connect()
    try:
        sql = "SELECT * FROM submission_packs WHERE id = ?"
        params = [pack_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(sql, params).fetchone()
        return _pub(row) if row else None
    finally:
        con.close()


def latest_for_paper(paper_id: str, user_id=None):
    con = db.connect()
    try:
        sql = "SELECT * FROM submission_packs WHERE paper_id = ?"
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        row = con.execute(sql + " ORDER BY rowid DESC LIMIT 1", params).fetchone()
        return _pub(row) if row else None
    finally:
        con.close()


def history_for_paper(paper_id: str, limit: int = 20, user_id=None) -> list:
    con = db.connect()
    try:
        sql = "SELECT * FROM submission_packs WHERE paper_id = ?"
        params = [paper_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        params.append(limit)
        rows = con.execute(
            sql + " ORDER BY rowid DESC LIMIT ?", params).fetchall()
        return [_pub(r) for r in rows]
    finally:
        con.close()


def save_draft(paper_id: str, journal_name: str, user: dict, tasks=None,
               include_declaration: bool = False,
               cover_letter: str = "") -> dict:
    """Create or update the current draft. A new attempt starts when the
    latest pack is already approved or submitted."""
    user_id = user.get("id")
    paper = db.get_paper(paper_id, user_id)
    if not paper:
        raise KeyError(paper_id)
    journal_name = (journal_name or "").strip()
    if not journal_name:
        raise ValueError("Choose or enter a journal first")

    facts = journal_facts(paper_id, journal_name, user_id)
    declaration = integrity.latest_for_paper(paper_id, user_id)
    checklist = build_checklist(paper, facts, declaration, _saved_tasks(tasks))
    letter = (cover_letter or "").strip()
    if not letter:
        letter = build_cover_letter(paper, user, facts, declaration,
                                    include_declaration)
    declaration_text = ""
    if include_declaration and declaration:
        declaration_text = (declaration.get("disclosure")
                            or declaration.get("statement") or "")

    now = _now()
    actor = user.get("username") or ""
    con = db.connect()
    try:
        latest = con.execute(
            "SELECT * FROM submission_packs WHERE paper_id = ? AND user_id = ? "
            "ORDER BY rowid DESC LIMIT 1", (paper_id, user_id)).fetchone()
        if latest and latest["state"] == "draft":
            pack_id = latest["id"]
            with con:
                con.execute(
                    "UPDATE submission_packs SET journal_name = ?, "
                    "journal_facts = ?, checklist = ?, cover_letter = ?, "
                    "include_declaration = ?, declaration_text = ?, "
                    "updated_at = ? WHERE id = ? AND user_id = ?",
                    (journal_name, json.dumps(facts, ensure_ascii=False),
                     json.dumps(checklist, ensure_ascii=False), letter,
                     1 if include_declaration else 0, declaration_text,
                     now, pack_id, user_id))
        else:
            pack_id = uuid.uuid4().hex[:12]
            with con:
                con.execute(
                    "INSERT INTO submission_packs(id,user_id,paper_id,journal_name,"
                    "journal_facts,checklist,cover_letter,include_declaration,"
                    "declaration_text,state,created_by,created_at,updated_at) "
                    "VALUES(?,?,?,?,?,?,?,?,?,'draft',?,?,?)",
                    (pack_id, user_id, paper_id, journal_name,
                     json.dumps(facts, ensure_ascii=False),
                     json.dumps(checklist, ensure_ascii=False), letter,
                     1 if include_declaration else 0, declaration_text,
                     actor, now, now))
    finally:
        con.close()
    return get_pack(pack_id, user_id)


def approve(paper_id: str, user: dict) -> dict:
    """Draft → approved. Blocks while a required checklist item is open."""
    user_id = user.get("id")
    pack = latest_for_paper(paper_id, user_id)
    if not pack:
        raise KeyError("No submission pack")
    if pack["state"] == "approved":
        raise ValueError("This pack is already approved")
    if pack["state"] == "submitted":
        raise ValueError("This pack was already submitted — start a new attempt")
    open_items = [i for i in pack["checklist"]
                  if i.get("status") == STATUS_TODO and i.get("required")]
    if open_items:
        labels = "; ".join(i["label"] for i in open_items)
        raise ValueError("Complete these required items first: " + labels)
    if not (pack.get("cover_letter") or "").strip():
        raise ValueError("The cover letter is empty — save a draft first")

    now = _now()
    actor = user.get("username") or ""
    con = db.connect()
    try:
        with con:
            cur = con.execute(
                "UPDATE submission_packs SET state = 'approved', "
                "approved_by = ?, approved_at = ?, updated_at = ? "
                "WHERE id = ? AND user_id = ? AND state = 'draft'",
                (actor, now, now, pack["id"], user_id))
            if cur.rowcount == 0:
                raise ValueError("The pack changed state — reload and try again")
            con.execute(
                "INSERT INTO paper_events(user_id,paper_id,event_type,from_status,"
                "to_status,note,actor,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (user_id, paper_id, "submission_approved", "", "",
                 f"Submission pack approved for {pack['journal_name']}",
                 actor, now))
    finally:
        con.close()
    return get_pack(pack["id"], user_id)


def mark_submitted(paper_id: str, user: dict) -> dict:
    """Approved → submitted (manual). Records the human action; never submits
    anything to a journal on the user's behalf."""
    user_id = user.get("id")
    pack = latest_for_paper(paper_id, user_id)
    if not pack:
        raise KeyError("No submission pack")
    if pack["state"] == "draft":
        raise ValueError("Approve the pack before marking it submitted")
    if pack["state"] == "submitted":
        raise ValueError("This pack is already marked submitted")

    paper = db.get_paper(paper_id, user_id)
    now = _now()
    actor = user.get("username") or ""
    con = db.connect()
    try:
        with con:
            cur = con.execute(
                "UPDATE submission_packs SET state = 'submitted', "
                "submitted_at = ?, updated_at = ? "
                "WHERE id = ? AND user_id = ? AND state = 'approved'",
                (now, now, pack["id"], user_id))
            if cur.rowcount == 0:
                raise ValueError("The pack changed state — reload and try again")
            con.execute(
                "INSERT INTO paper_events(user_id,paper_id,event_type,from_status,"
                "to_status,note,actor,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (user_id, paper_id, "submission_marked", "", "",
                 f"Submission recorded manually for {pack['journal_name']}",
                 actor, now))
    finally:
        con.close()

    if paper and paper["status"] in PRE_SUBMISSION:
        fields = {}
        if not (paper.get("submission_date") or "").strip():
            fields["submission_date"] = _today()
        if fields:
            db.update_paper(paper_id, fields, actor=actor, user_id=user_id)
        db.change_status(paper_id, "submitted",
                         note=f"Submission pack {pack['id']} marked submitted",
                         actor=actor, user_id=user_id)
    return get_pack(pack["id"], user_id)


def export_text(pack: dict, paper: dict) -> str:
    """Plain-text pack for download or print. Unknown values stay labelled."""
    facts = pack.get("facts") or {}
    lines = [
        "HAXNO Research Hub — submission pack",
        f"Generated {date.today().isoformat()} from stored metadata. "
        "Unknown values are marked, not guessed.",
        "",
        "PAPER",
        f"Title: {paper.get('title') or 'Not stored'}",
        f"Authors: {paper.get('authors') or 'Not stored'}",
        f"Journal: {pack.get('journal_name') or 'Not selected'}",
        f"State: {str(pack.get('state') or 'draft').upper()}",
        "",
        "JOURNAL FACTS (stored provider metadata)",
    ]

    def fact(label, value, unknown="Unknown — not stored"):
        lines.append(f"{label}: {value if value not in (None, '') else unknown}")

    fact("Publisher", facts.get("publisher"))
    fact("ISSN", facts.get("issn"))
    doaj = facts.get("is_in_doaj")
    fact("DOAJ", "Listed" if doaj is True else "Not listed" if doaj is False else "")
    fact("Licence", facts.get("license"))
    apc = facts.get("apc")
    fact("APC", "No APC reported by DOAJ" if apc is False
         else "APC reported — confirm funding" if apc is True else "")
    fact("Review process", facts.get("review_process"))
    weeks = facts.get("publication_time_weeks")
    fact("Expected publication time",
         f"About {weeks} weeks (provider estimate)" if weeks is not None else "")
    fact("Source", facts.get("source"))
    fact("Retrieved", facts.get("retrieved_at"))

    lines += ["", "CHECKLIST"]
    marks = {STATUS_DONE: "[x]", STATUS_TODO: "[ ]", STATUS_UNKNOWN: "[?]"}
    for item in pack.get("checklist") or []:
        mark = marks.get(item.get("status"), "[?]")
        lines.append(f"{mark} {item.get('label')} — {item.get('detail')}")

    lines += ["", "COVER LETTER", (pack.get("cover_letter") or "").strip()]

    lines += ["", "DECLARATION"]
    if pack.get("include_declaration") and pack.get("declaration_text"):
        lines.append(pack["declaration_text"])
    else:
        lines.append("Not included in this pack.")

    lines += ["", "AUDIT"]
    lines.append(f"Created: {pack.get('created_at') or '—'} "
                 f"by {pack.get('created_by') or '—'}")
    lines.append(f"Approved: {pack.get('approved_at') or '—'} "
                 f"by {pack.get('approved_by') or '—'}")
    lines.append(f"Submitted: {pack.get('submitted_at') or '—'}")
    lines += ["", "This pack does not predict acceptance. The author submits "
                  "through the journal's own system."]
    return "\n".join(lines).strip() + "\n"
