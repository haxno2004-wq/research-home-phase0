"""ORCID public-record import (Phase 5).

Honest-by-construction rules:
- Only the public ORCID API v3.0 is used. There is no OAuth flow and no
  token, password or private ORCID data is stored.
- An import runs only after explicit consent from the signed-in user. The
  ORCID iD is the only identifier transmitted; manuscripts, notes and files
  never leave this machine.
- Works are stored with source ``orcid`` and the retrieval timestamp. Author
  lists are often absent from ORCID work summaries, so imported authors stay
  blank - they are never inferred or invented.
- Demo papers are never matched. Existing real papers are linked by a stable
  ORCID work key first, then by DOI, then by normalized title + year.
- Provider failures become ``SourceError`` and a failed import row. Nothing is
  fabricated and no placeholder publication is created.
"""
import os
import re
from datetime import datetime, timezone

from research_hub import db
from research_hub.sources import base as source_base

API = "https://pub.orcid.org/v3.0"
MAX_MESSAGE = 500

# ORCID's public API is licensed for non-commercial use only. Paid mode is an
# explicit, operator-controlled switch: when it is on, this module must never
# contact ORCID. The environment is read on every call so a restart or a test
# cannot inherit a stale import-time value.
PAID_MODE_ENV = "RH_PAID_MODE"
_PAID_MODE_VALUES = frozenset({"1", "true", "yes", "on"})

DISABLED_MESSAGE = (
    "ORCID import is unavailable in the paid pilot: ORCID's public API is "
    "licensed for non-commercial use only, so this instance does not call it "
    "while paid mode is on. Existing ORCID-sourced records remain readable."
)

_ORCID_PREFIX = re.compile(r"^(?:https?://)?(?:www\.)?orcid\.org/", re.I)


class InvalidOrcid(ValueError):
    """The supplied ORCID iD is empty, malformed or fails the checksum."""


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def paid_mode() -> bool:
    """True when this instance is configured for commercial use.

    Set ``RH_PAID_MODE=1`` (or true/yes/on) before serving a paid pilot. The
    flag exists because ORCID's public API licence does not permit commercial
    use; it is intentionally independent of any UI state.
    """
    return (os.environ.get(PAID_MODE_ENV, "").strip().lower()
            in _PAID_MODE_VALUES)


def import_enabled() -> bool:
    """Whether the ORCID public-record import may run on this instance."""
    return not paid_mode()


def disabled_message() -> str:
    """The honest, user-facing reason ORCID import is unavailable."""
    return DISABLED_MESSAGE


def normalize_orcid(value: str) -> str:
    """Return the canonical hyphenated ORCID iD, or "" when invalid.

    Accepts a bare iD, an ORCID URL, an ``ORCID:`` prefix, spaces instead of
    hyphens and lowercase ``x``. The ISO 7064 11,2 checksum is enforced, so a
    typo cannot silently point at somebody else's record.
    """
    raw = (value or "").strip()
    if not raw:
        return ""
    raw = re.sub(r"^orcid:\s*", "", raw, flags=re.I)
    raw = _ORCID_PREFIX.sub("", raw).strip().strip("/")
    compact = re.sub(r"[\s-]", "", raw).upper()
    if len(compact) != 16 or not re.fullmatch(r"\d{15}[\dX]", compact):
        return ""
    total = 0
    for digit in compact[:15]:
        total = (total + int(digit)) * 2
    check = (12 - total % 11) % 11
    expected = "X" if check == 10 else str(check)
    if compact[15] != expected:
        return ""
    return "-".join((compact[:4], compact[4:8], compact[8:12], compact[12:]))


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def _int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _publication_date(parts: dict) -> str:
    year = _int((parts.get("year") or {}).get("value"))
    if not year:
        return ""
    out = f"{year:04d}"
    month = _int((parts.get("month") or {}).get("value"))
    day = _int((parts.get("day") or {}).get("value"))
    if month and 1 <= month <= 12:
        out += f"-{month:02d}"
        if day and 1 <= day <= 31:
            out += f"-{day:02d}"
    return out


def _doi_of(summary: dict) -> str:
    ids = ((summary.get("external-ids") or {}).get("external-id") or [])
    for ext in ids:
        if not isinstance(ext, dict):
            continue
        if (ext.get("external-id-type") or "").strip().lower() != "doi":
            continue
        raw = (ext.get("external-id-value") or "").strip()
        if not raw:
            url = ext.get("external-id-url")
            if isinstance(url, dict):
                raw = (url.get("value") or "").strip()
            elif isinstance(url, str):
                raw = url.strip()
        doi = source_base.clean_doi(raw)
        if doi.lower().startswith("10."):
            return doi
    return ""


def _title_of(summary: dict) -> str:
    title = summary.get("title")
    if isinstance(title, str):
        return title.strip()
    if not isinstance(title, dict):
        return ""
    inner = title.get("title")
    if isinstance(inner, str):
        return inner.strip()
    if isinstance(inner, dict):
        return (inner.get("value") or "").strip()
    return ""


def _text_of(node) -> str:
    if isinstance(node, str):
        return node.strip()
    if isinstance(node, dict):
        return (node.get("value") or "").strip()
    return ""


def _work_from_summary(summary: dict):
    if not isinstance(summary, dict):
        return None
    title = _title_of(summary)
    if not title:
        return None
    put = summary.get("put-code")
    put_code = str(put).strip() if put not in (None, "") else ""
    doi = _doi_of(summary)
    date_parts = summary.get("publication-date") or {}
    year = _int((date_parts.get("year") or {}).get("value"))
    publication_date = _publication_date(date_parts)
    key = (f"put:{put_code}" if put_code
           else f"doi:{doi.lower()}" if doi
           else f"title:{_norm_title(title)}|{year or ''}")
    return {
        "work_key": key,
        "put_code": put_code,
        "title": title,
        "year": year,
        "venue": _text_of(summary.get("journal-title")),
        "doi": doi,
        "type": (summary.get("type") or "").strip(),
        "url": _text_of(summary.get("url")),
        "publication_date": publication_date,
    }


def _identity_keys(work: dict) -> list:
    keys = [work["work_key"]]
    if work["doi"]:
        keys.append("doi:" + work["doi"].lower())
    if work["title"]:
        keys.append(f"title:{_norm_title(work['title'])}|{work['year'] or ''}")
    return keys


def parse_works(data: dict):
    """Parse an ORCID ``/works`` response into normalized work summaries.

    Returns ``(works, skipped)`` where ``skipped`` counts raw summaries that
    were duplicates or had no usable title. A structurally unexpected response
    raises SourceError instead of pretending the record is empty.
    """
    if not isinstance(data, dict) or "group" not in data:
        raise source_base.SourceError("ORCID returned an unexpected response")
    works, seen, raw = [], set(), 0
    for group in data.get("group") or []:
        for summary in (group or {}).get("work-summary") or []:
            raw += 1
            work = _work_from_summary(summary)
            if not work:
                continue
            keys = _identity_keys(work)
            if any(k in seen for k in keys):
                continue
            seen.update(keys)
            works.append(work)
    return works, raw - len(works)


def fetch_works(orcid_value: str) -> dict:
    """Fetch the public works list for an ORCID iD.

    Returns ``{"orcid": canonical, "works": [...], "skipped": n}``. Only the
    ORCID iD is sent to the provider.
    """
    oid = normalize_orcid(orcid_value)
    if not oid:
        raise InvalidOrcid("Enter a valid ORCID iD (0000-0000-0000-0000) first")
    data = source_base.get_json(f"{API}/{oid}/works", not_found_ok=True)
    if data is None:
        raise source_base.SourceError(
            "ORCID record not found, or its public works are unavailable")
    works, skipped = parse_works(data)
    return {"orcid": oid, "works": works, "skipped": skipped}


def _paper_doi(paper: dict) -> str:
    return source_base.clean_doi(paper.get("doi") or "").lower()


def _add_to_indexes(paper: dict, by_doi: dict, by_title: dict):
    doi = _paper_doi(paper)
    if doi:
        by_doi.setdefault(doi, []).append(paper)
    title = _norm_title(paper.get("title") or "")
    year = _int(paper.get("year"))
    if title and year:
        by_title.setdefault((title, year), []).append(paper)


def _match_existing(work: dict, by_doi: dict, by_title: dict, used: set):
    """Return ``(paper, ambiguous)`` without guessing between duplicates."""
    doi = (work.get("doi") or "").lower()
    if doi:
        candidates = [p for p in by_doi.get(doi, []) if p["id"] not in used]
        if len(candidates) == 1:
            return candidates[0], False
        if len(candidates) > 1:
            return None, True
    year = work.get("year")
    title = _norm_title(work.get("title") or "")
    if not title or year is None:
        return None, False
    candidates = [p for p in by_title.get((title, int(year)), [])
                  if p["id"] not in used]
    # If both sides carry a DOI, a title+year match with a different DOI is a
    # different work and must not be linked.
    candidates = [p for p in candidates
                  if not (doi and _paper_doi(p) and _paper_doi(p) != doi)]
    if len(candidates) == 1:
        return candidates[0], False
    return None, len(candidates) > 1


def _import_note(oid: str, imported_at: str, work: dict) -> str:
    work_type = work.get("type") or "not stated"
    return (f"Imported from the public ORCID record {oid} on {imported_at}. "
            f"ORCID work type: {work_type}. The ORCID work summary did not "
            "include an author list, so authors remain blank and were not "
            "invented.")


def _message(created: int, linked: int, skipped: int, total: int) -> str:
    if total == 0:
        return "No public works were found on this ORCID record."
    parts = [f"{created} new", f"{linked} linked or refreshed"]
    if skipped:
        parts.append(f"{skipped} skipped")
    return "ORCID import complete: " + ", ".join(parts) + "."


def import_works(user: dict, requested_orcid: str = "") -> dict:
    """Import the signed-in user's public ORCID works.

    The caller must enforce explicit consent before calling this function.
    The result contains only real counts from this run, and a failed fetch is
    recorded as a failed import row before the SourceError is re-raised.
    """
    oid = normalize_orcid(requested_orcid or (user or {}).get("orcid") or "")
    if not oid:
        raise InvalidOrcid("Add a valid ORCID iD in Settings before importing")

    imported_at = _now()
    try:
        fetched = fetch_works(oid)
    except source_base.SourceError as exc:
        db.record_orcid_import(user["id"], oid, 0, 0, 0, 0,
                               status="error", message=str(exc)[:MAX_MESSAGE])
        raise

    works = fetched["works"]
    ignored = fetched["skipped"]
    total = len(works) + ignored

    papers = [p for p in db.list_papers(user["id"]) if not p.get("is_demo")]
    by_doi, by_title = {}, {}
    for paper in papers:
        _add_to_indexes(paper, by_doi, by_title)

    created = linked = ambiguous = 0
    used = set()
    for work in works:
        mapped = db.orcid_work_paper(user["id"], oid, work["work_key"])
        paper = db.get_paper(mapped, user["id"]) if mapped else None
        if paper and paper.get("is_demo"):
            paper = None

        if not paper:
            paper, is_ambiguous = _match_existing(work, by_doi, by_title, used)
            if is_ambiguous:
                ambiguous += 1
                continue

        payload = {
            "orcid": oid,
            "work_key": work["work_key"],
            "put_code": work["put_code"],
            "title": work["title"],
            "year": work["year"],
            "venue": work["venue"],
            "doi": work["doi"],
            "type": work["type"],
            "url": work["url"],
            "publication_date": work["publication_date"],
            "authors": "",
            "authors_note": (
                "ORCID work summaries often omit authors; blank means "
                "not provided, never inferred."),
            "retrieved_via": "ORCID public API v3.0",
        }

        if paper:
            db.record_source(paper["id"], "orcid", work["doi"], payload)
            db.link_orcid_work(user["id"], oid, work["work_key"], paper["id"])
            used.add(paper["id"])
            linked += 1
            continue

        paper = db.create_paper({
            "title": work["title"],
            "authors": "",
            "year": work["year"],
            "venue": work["venue"],
            "doi": work["doi"],
            "status": "published",
            "journal_name": "",
            "publication_date": work["publication_date"],
            "notes": _import_note(oid, imported_at, work),
        }, user_id=user["id"], actor=user["username"])
        db.record_source(paper["id"], "orcid", work["doi"], payload)
        db.link_orcid_work(user["id"], oid, work["work_key"], paper["id"])
        _add_to_indexes(paper, by_doi, by_title)
        used.add(paper["id"])
        created += 1

    skipped = ignored + ambiguous
    message = _message(created, linked, skipped, total)
    if ambiguous:
        noun = "work" if ambiguous == 1 else "works"
        verb = "was" if ambiguous == 1 else "were"
        message += (f" {ambiguous} {noun} matched more than one existing "
                    f"paper and {verb} skipped rather than linked to the wrong "
                    "record.")
    if skipped - ambiguous:
        n = skipped - ambiguous
        summary = "summary was" if n == 1 else "summaries were"
        message += (f" {n} duplicate or untitled ORCID {summary} ignored.")
    run = db.record_orcid_import(user["id"], oid, created, linked, skipped,
                                 total, status="ok", message=message)
    return {
        "status": "ok",
        "orcid": oid,
        "created": created,
        "linked": linked,
        "skipped": skipped,
        "total": total,
        "message": message,
        "imported_at": run["imported_at"],
    }
