"""Research Home feed + private local researcher follows (Phase 4c).

Honest by construction:
- Items are real works from OpenAlex (CC0 metadata), filtered to recent
  articles/reviews. Google Scholar and ResearchGate are NOT scraped: neither
  offers a permitted public feed API, and both prohibit crawling.
- Provider dates are validated: future-dated or implausible records exposed by
  Crossref/OpenAlex are dropped instead of shown as "latest".
- Personalization uses only the user's own real papers (demo papers are
  excluded) and saved library titles. If there is no signal, the feed says so
  and falls back to a broad recent-articles feed.
- Follows are local and private: no public follower counts, no posting, no
  comments. Every follow is scoped to the signed-in user.
- Responses are cached for 6 hours; a manual refresh is allowed every
  15 minutes and each live query consumes one OpenAlex quota call.
"""
import hashlib
import json
import re
import uuid
from datetime import date, datetime, timedelta, timezone

from research_hub import db, journals, literature, textproc
from research_hub.sources import openalex
from research_hub.sources import base as source_base

CACHE_HOURS = 6
REFRESH_COOLDOWN_MINUTES = 15
MAX_FOLLOWS = 20
FEED_LIMIT = 20
PERSONAL_WINDOW_DAYS = 60
BROAD_WINDOW_DAYS = 14
FOLLOWING_WINDOW_DAYS = 180
MAX_FOCUS_QUERIES = 2
MAX_SUGGESTIONS = 8
MAX_QUERY_CHARS = 120

DISCLAIMER = (
    "Recent works indexed by OpenAlex (CC0 metadata). \u201cLatest\u201d means "
    "recently published or indexed by the provider \u2014 coverage varies by "
    "field and publisher, and this is not a complete or real-time record. "
    "Author identity comes from OpenAlex and is not independently verified.")

_OPENALEX_ID = re.compile(r"^(?:https?://openalex\.org/)?(A\d+)$", re.I)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today() -> date:
    return date.today()


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def _cache_key(kind: str, payload: dict) -> str:
    raw = json.dumps({"kind": kind, **payload}, sort_keys=True).encode("utf-8")
    return "feed:" + hashlib.sha256(raw).hexdigest()[:40]


def _cache_get(key: str):
    con = db.connect()
    try:
        row = con.execute(
            "SELECT payload, retrieved_at, expires_at FROM search_cache "
            "WHERE key = ?", (key,)).fetchone()
        if not row or row["expires_at"] <= _now():
            return None
        return {"payload": json.loads(row["payload"]),
                "retrieved_at": row["retrieved_at"]}
    finally:
        con.close()


def _cache_get_any(key: str):
    con = db.connect()
    try:
        row = con.execute(
            "SELECT payload, retrieved_at FROM search_cache WHERE key = ?",
            (key,)).fetchone()
        return ({"payload": json.loads(row["payload"]),
                 "retrieved_at": row["retrieved_at"]} if row else None)
    finally:
        con.close()


def _cache_put(key: str, payload: dict, retrieved_at: str):
    expires = (datetime.now(timezone.utc) + timedelta(hours=CACHE_HOURS)) \
        .isoformat(timespec="seconds")
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO search_cache(key,provider,payload,retrieved_at,"
                "expires_at) VALUES(?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                "payload=excluded.payload, retrieved_at=excluded.retrieved_at, "
                "expires_at=excluded.expires_at",
                (key, "openalex_feed", json.dumps(payload), retrieved_at, expires))
    finally:
        con.close()


def _age_seconds(retrieved_at: str) -> int:
    try:
        then = datetime.fromisoformat(retrieved_at)
        if then.tzinfo is None:
            then = then.replace(tzinfo=timezone.utc)
        return max(0, int((datetime.now(timezone.utc) - then).total_seconds()))
    except (TypeError, ValueError):
        return 10 ** 9


def _focus_queries(user: dict) -> list:
    """Two deterministic phrases from the user's real papers, then library."""
    queries = []

    def add(raw):
        raw = (raw or "").strip().lower()[:MAX_QUERY_CHARS]
        if len(raw) >= 3 and raw not in queries:
            queries.append(raw)

    for paper in db.list_papers():
        if paper.get("is_demo"):
            continue          # demo records must never steer a real feed
        for phrase in journals.build_queries(paper):
            add(phrase)
            if len(queries) >= MAX_FOCUS_QUERIES:
                return queries

    for item in literature.list_items():
        owner = item.get("created_by") or ""
        if owner and owner != user.get("id"):
            continue
        text = " ".join([item.get("title") or "", item.get("tags") or "",
                         item.get("notes") or ""])
        for phrase in textproc.bigrams(text, limit=1):
            add(phrase)
            if len(queries) >= MAX_FOCUS_QUERIES:
                return queries
    return queries


def _sane(item: dict, today: date) -> bool:
    if not (item.get("title") or "").strip():
        return False
    if item.get("is_retracted"):
        return False
    if (item.get("type") or "").lower() not in ("article", "review"):
        return False
    raw_date = (item.get("publication_date") or "").strip()
    if raw_date:
        try:
            published = date.fromisoformat(raw_date[:10])
        except ValueError:
            return False
        return 1900 <= published.year and published <= today
    year = item.get("year")
    return isinstance(year, int) and 1900 <= year <= today.year


def _dedupe(items: list) -> list:
    out, seen = [], set()
    for item in items:
        doi = (item.get("doi") or "").strip().lower()
        key = "d:" + doi if doi else "t:" + _norm_title(item.get("title", ""))
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _external(user_id: str, **kwargs) -> list:
    """Count one quota call, then fetch. Raises QuotaExceeded/SourceError."""
    literature.consume_quota(user_id, "openalex")
    return openalex.recent_works(**kwargs)


def _present(payload: dict, user: dict, cached: bool,
             cooldown: int = 0, stale: bool = False) -> dict:
    follows = list_follows(user["id"])
    followed = {f["openalex_id"]: f for f in follows}
    suggestions, seen = [], set()
    user_orcid = _clean_orcid(user.get("orcid") or "").lower()
    for item in payload.get("items", []):
        for author in item.get("author_details") or []:
            oid = author.get("openalex_id") or ""
            name = (author.get("name") or "").strip()
            if not oid or not name or oid in seen or oid in followed:
                continue
            if user_orcid and (author.get("orcid") or "").lower() == user_orcid:
                continue
            seen.add(oid)
            suggestions.append({
                "openalex_id": oid, "display_name": name,
                "orcid": author.get("orcid") or "",
                "institution": author.get("institution") or "",
            })
    counts = {}
    for item in payload.get("items", []):
        for author in item.get("author_details") or []:
            oid = author.get("openalex_id") or ""
            if oid:
                counts[oid] = counts.get(oid, 0) + 1
    suggestions.sort(key=lambda a: (-counts.get(a["openalex_id"], 0),
                                    a["display_name"].lower()))
    return {
        **payload,
        "cached": cached,
        "stale": stale,
        "cooldown_seconds": cooldown,
        "cache_hours": CACHE_HOURS,
        "refresh_cooldown_minutes": REFRESH_COOLDOWN_MINUTES,
        "followed_count": len(follows),
        "follow_limit": MAX_FOLLOWS,
        "follows": follows,
        "suggested_authors": suggestions[:MAX_SUGGESTIONS],
        "source": "openalex",
        "usage": literature.usage(user["id"])["openalex"],
        "disclaimer": DISCLAIMER,
    }


def latest(user: dict, refresh: bool = False) -> dict:
    """Latest-in-field feed for the signed-in user (cached, quota-bounded)."""
    queries = _focus_queries(user)
    mode = "personalized" if queries else "broad"
    today = _today()
    window = PERSONAL_WINDOW_DAYS if queries else BROAD_WINDOW_DAYS
    key = _cache_key("latest", {"queries": queries, "today": today.isoformat(),
                                "window": window})
    hit = _cache_get(key)
    if hit and not refresh:
        return _present(hit["payload"], user, cached=True)
    if hit and refresh:
        age = _age_seconds(hit["retrieved_at"])
        cooldown = REFRESH_COOLDOWN_MINUTES * 60 - age
        if cooldown > 0:
            return _present(hit["payload"], user, cached=True,
                            cooldown=cooldown)
    if not hit and refresh:
        pass

    errors, items, used_queries, skipped = {}, [], [], 0
    if queries:
        for q in queries:
            try:
                rows = _external(
                    user["id"], search=q,
                    from_date=(today - timedelta(days=PERSONAL_WINDOW_DAYS))
                    .isoformat(),
                    to_date=today.isoformat(), limit=12)
            except (literature.QuotaExceeded, source_base.SourceError) as exc:
                errors["openalex"] = str(exc)
                break
            items.extend(rows)
            used_queries.append(q)
        if not items and not errors:
            mode = "broad-fallback"
            queries = []
            window = BROAD_WINDOW_DAYS
    if not items and not errors:
        try:
            rows = _external(
                user["id"], search="",
                from_date=(today - timedelta(days=BROAD_WINDOW_DAYS))
                .isoformat(),
                to_date=today.isoformat(), limit=FEED_LIMIT)
            items.extend(rows)
        except (literature.QuotaExceeded, source_base.SourceError) as exc:
            errors["openalex"] = str(exc)

    clean = []
    for item in _dedupe(items):
        if _sane(item, today):
            clean.append(item)
        else:
            skipped += 1
    clean = clean[:FEED_LIMIT]
    for item in clean:
        item["retrieved_at"] = _now()

    if not clean and errors and hit:
        return _present({**hit["payload"], "errors": errors}, user,
                        cached=True, stale=True)

    payload = {
        "mode": mode,
        "queries": used_queries if mode != "broad" else [],
        "items": clean,
        "filtered_out": skipped,
        "window_days": window,
        "retrieved_at": _now(),
        "errors": errors,
    }
    if clean:
        _cache_put(key, payload, payload["retrieved_at"])
    return _present(payload, user, cached=False)


def following(user: dict, refresh: bool = False) -> dict:
    """Recent works by the authors this user follows (one cached call)."""
    follows = list_follows(user["id"])
    if not follows:
        return {
            "items": [], "follows": [], "cached": False, "stale": False,
            "cooldown_seconds": 0, "cache_hours": CACHE_HOURS,
            "retrieved_at": None, "errors": {}, "source": "openalex",
            "followed_count": 0, "disclaimer": DISCLAIMER,
            "follow_limit": MAX_FOLLOWS,
            "message": "You are not following any researchers yet.",
        }
    ids = sorted(f["openalex_id"] for f in follows)
    today = _today()
    window = FOLLOWING_WINDOW_DAYS
    key = _cache_key("following", {"ids": ids, "today": today.isoformat(),
                                   "window": window})
    hit = _cache_get(key)
    if hit and not refresh:
        return {**_following_present(hit["payload"], follows),
                "cached": True}
    if hit and refresh:
        age = _age_seconds(hit["retrieved_at"])
        cooldown = REFRESH_COOLDOWN_MINUTES * 60 - age
        if cooldown > 0:
            return {**_following_present(hit["payload"], follows),
                    "cached": True, "cooldown_seconds": cooldown}

    errors, items = {}, []
    try:
        rows = _external(
            user["id"], search="", author_ids=ids,
            from_date=(today - timedelta(days=window)).isoformat(),
            to_date=today.isoformat(), limit=FEED_LIMIT)
        items.extend(rows)
    except (literature.QuotaExceeded, source_base.SourceError) as exc:
        errors["openalex"] = str(exc)

    clean = _dedupe([i for i in items if _sane(i, today)])[:FEED_LIMIT]
    for item in clean:
        item["retrieved_at"] = _now()
    if not clean and errors and hit:
        return {**_following_present({**hit["payload"], "errors": errors}, follows),
                "cached": True, "stale": True}
    payload = {"items": clean, "retrieved_at": _now(),
               "window_days": window, "errors": errors}
    if clean:
        _cache_put(key, payload, payload["retrieved_at"])
    return _following_present(payload, follows)


def _following_present(payload: dict, follows: list) -> dict:
    return {
        **payload,
        "follows": follows,
        "cached": False,
        "stale": False,
        "cooldown_seconds": 0,
        "cache_hours": CACHE_HOURS,
        "refresh_cooldown_minutes": REFRESH_COOLDOWN_MINUTES,
        "followed_count": len(follows),
        "follow_limit": MAX_FOLLOWS,
        "source": "openalex",
        "disclaimer": DISCLAIMER,
        "message": "" if payload.get("items") else
                   "No recent works found for the researchers you follow.",
    }


# ---------------- private follows ----------------

def _clean_openalex_id(raw: str) -> str:
    m = _OPENALEX_ID.match((raw or "").strip())
    if not m:
        raise ValueError("Not a valid OpenAlex author ID")
    return "https://openalex.org/" + m.group(1).upper()


def _clean_orcid(raw: str) -> str:
    orcid = (raw or "").strip()
    for prefix in ("https://orcid.org/", "http://orcid.org/", "orcid:"):
        if orcid.lower().startswith(prefix):
            orcid = orcid[len(prefix):]
    return orcid[:40]


def list_follows(user_id: str) -> list:
    con = db.connect()
    try:
        return [dict(r) for r in con.execute(
            "SELECT * FROM followed_authors WHERE user_id = ? "
            "ORDER BY created_at DESC", (user_id,))]
    finally:
        con.close()


def follow(user: dict, openalex_id: str, display_name: str,
           orcid: str = "", institution: str = "") -> dict:
    oid = _clean_openalex_id(openalex_id)
    name = (display_name or "").strip()[:200]
    inst = (institution or "").strip()[:300]
    if not name:
        raise ValueError("An author name is required to follow")
    existing = next((f for f in list_follows(user["id"])
                     if f["openalex_id"] == oid), None)
    if existing:
        return {**existing, "duplicate": True}
    if len(list_follows(user["id"])) >= MAX_FOLLOWS:
        raise ValueError(
            f"You can follow up to {MAX_FOLLOWS} researchers in the beta")
    fid = uuid.uuid4().hex[:12]
    now = _now()
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO followed_authors(id,user_id,openalex_id,"
                "display_name,orcid,institution,created_at) VALUES(?,?,?,?,?,?,?)",
                (fid, user["id"], oid, name, _clean_orcid(orcid), inst, now))
        row = con.execute("SELECT * FROM followed_authors WHERE id = ?",
                          (fid,)).fetchone()
    finally:
        con.close()
    return {**dict(row), "duplicate": False}


def unfollow(user_id: str, follow_id: str) -> bool:
    con = db.connect()
    try:
        with con:
            cur = con.execute(
                "DELETE FROM followed_authors WHERE id = ? AND user_id = ?",
                (follow_id, user_id))
        return cur.rowcount > 0
    finally:
        con.close()
