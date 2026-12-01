"""Literature discovery, saved library and comparison matrices (Phase 4b).

Honest by construction:
- results come from Crossref and OpenAlex (both free/open metadata), each
  stored with its source and retrieval date;
- nothing is fabricated: a provider failure is reported in `errors`, a
  missing field stays empty and renders as "not available";
- every search is cached in SQLite for 24 hours and capped per user per day
  so API budgets stay predictable;
- saving deduplicates by DOI (case-insensitive) or title+year.
"""
import hashlib
import json
import re
import uuid
from datetime import datetime, timedelta, timezone

from research_hub import db
from research_hub.sources import base as source_base
from research_hub.sources import crossref, openalex

CACHE_HOURS = 24
DAILY_CALL_LIMIT = 30          # per provider, per user
MAX_LIBRARY_ITEMS = 5000

DEFAULT_COLUMNS = ["Authors", "Year", "Venue", "Method", "Dataset",
                   "Key finding", "Limitations", "Relevance / gap"]


class QuotaExceeded(ValueError):
    """The per-user daily external-call budget for this provider is spent."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def _cache_key(provider: str, query: str, limit: int) -> str:
    raw = f"{provider}|{query.strip().lower()}|{limit}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:40]


def _cache_get(key: str):
    con = db.connect()
    try:
        row = con.execute(
            "SELECT payload, retrieved_at, expires_at FROM search_cache WHERE key = ?",
            (key,)).fetchone()
        if not row:
            return None
        if row["expires_at"] <= _now():
            return None
        return {"payload": json.loads(row["payload"]),
                "retrieved_at": row["retrieved_at"]}
    finally:
        con.close()


def _cache_put(key: str, provider: str, payload, retrieved_at: str):
    expires = (datetime.now(timezone.utc) + timedelta(hours=CACHE_HOURS)) \
        .isoformat(timespec="seconds")
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO search_cache(key,provider,payload,retrieved_at,expires_at) "
                "VALUES(?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                "payload=excluded.payload, retrieved_at=excluded.retrieved_at, "
                "expires_at=excluded.expires_at",
                (key, provider, json.dumps(payload), retrieved_at, expires))
    finally:
        con.close()


def usage(user_id: str) -> dict:
    con = db.connect()
    try:
        rows = con.execute(
            "SELECT provider, calls FROM api_usage WHERE user_id = ? AND day = ?",
            (user_id, _today())).fetchall()
    finally:
        con.close()
    used = {r["provider"]: r["calls"] for r in rows}
    return {p: {"used": used.get(p, 0), "limit": DAILY_CALL_LIMIT}
            for p in ("crossref", "openalex")}


def consume_quota(user_id: str, provider: str):
    """Atomically count one external call; raise when the daily cap is hit."""
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO api_usage(user_id,day,provider,calls) VALUES(?,?,?,1) "
                "ON CONFLICT(user_id,day,provider) DO UPDATE SET calls = calls + 1",
                (user_id, _today(), provider))
            row = con.execute(
                "SELECT calls FROM api_usage WHERE user_id=? AND day=? AND provider=?",
                (user_id, _today(), provider)).fetchone()
        if row["calls"] > DAILY_CALL_LIMIT:
            with con:
                con.execute(
                    "UPDATE api_usage SET calls = calls - 1 WHERE user_id=? AND day=? "
                    "AND provider=?", (user_id, _today(), provider))
            raise QuotaExceeded(
                f"Daily {provider} search limit ({DAILY_CALL_LIMIT}) reached. "
                "Cached results are still served; try again tomorrow.")
    finally:
        con.close()


def _merge(candidates):
    """Deduplicate by DOI (lowercase) or normalized title; keep first order."""
    merged, order = {}, []
    for c in candidates:
        doi = (c.get("doi") or "").strip().lower()
        key = "d:" + doi if doi else "t:" + _norm_title(c.get("title", ""))
        if not doi and not _norm_title(c.get("title", "")):
            continue
        if key in merged:
            m = merged[key]
            for f, v in c.items():
                if f == "open_access":
                    m[f] = bool(m.get(f)) or bool(v)
                elif v not in (None, "", []) and m.get(f) in (None, "", []):
                    m[f] = v
            if c["source"] not in m["providers"]:
                m["providers"].append(c["source"])
            m["source"] = "+".join(m["providers"])
        else:
            c = dict(c)
            c["providers"] = [c["source"]]
            merged[key] = c
            order.append(key)
    return [merged[k] for k in order]


def search(user_id: str, query: str, limit: int = 10) -> dict:
    """Search Crossref + OpenAlex with caching and a per-day call budget."""
    q = (query or "").strip()
    if len(q) < 2:
        raise ValueError("Enter at least two characters to search")
    limit = max(1, min(int(limit or 10), 20))
    now = _now()
    result = {"query": q, "results": [], "errors": {}, "cached": {},
              "retrieved_at": now, "usage": None}
    candidates = []

    for provider, fn in (("crossref", crossref.search_works),
                         ("openalex", openalex.search_works)):
        key = _cache_key(provider, q, limit)
        hit = _cache_get(key)
        if hit:
            result["cached"][provider] = True
            for item in hit["payload"]:
                candidates.append(dict(item))
            continue
        try:
            consume_quota(user_id, provider)
        except QuotaExceeded as exc:
            result["cached"][provider] = False
            result["errors"][provider] = str(exc)
            continue
        try:
            rows = fn(q, limit=limit)
        except source_base.SourceError as exc:
            result["cached"][provider] = False
            result["errors"][provider] = str(exc)
            continue
        result["cached"][provider] = False
        stamped = []
        for r in rows:
            item = {
                "title": r.get("title") or "",
                "authors": r.get("authors") or "",
                "year": r.get("year"),
                "venue": r.get("venue") or "",
                "doi": source_base.clean_doi(r.get("doi") or ""),
                "abstract": r.get("abstract") or "",
                "url": (r.get("url") or r.get("oa_url") or ""),
                "cited_by_count": (r.get("cited_by_count") if r.get("cited_by_count")
                                   is not None else r.get("citations_crossref")),
                "open_access": bool(r.get("open_access")),
                "source": provider,
                "external_id": r.get("external_id") or r.get("oa_id") or "",
                "retrieved_at": now,
            }
            if item["title"] or item["doi"]:
                stamped.append(item)
        _cache_put(key, provider, stamped, now)
        candidates.extend(stamped)

    result["results"] = _merge(candidates)
    result["usage"] = usage(user_id)
    return result


def _network_node(work: dict, kind: str, relation: str, retrieved_at: str,
                  node_id: str) -> dict:
    return {
        "id": node_id,
        "kind": kind,
        "title": work.get("title") or "Title unavailable in source",
        "authors": work.get("authors") or "",
        "year": work.get("year"),
        "venue": work.get("venue") or "",
        "doi": source_base.clean_doi(work.get("doi") or ""),
        "oa_id": (work.get("oa_id") or "").strip(),
        "source": "openalex",
        "retrieved_at": retrieved_at or "",
        "relation": relation,
        "relations": [relation],
        "degree": 0,
    }


def _add_network_node(nodes: dict, work: dict, kind: str, relation: str,
                      retrieved_at: str, fallback_id: str) -> str:
    oid = (work.get("oa_id") or "").strip()
    node_id = oid or fallback_id
    if node_id in nodes:
        node = nodes[node_id]
        if relation not in node["relations"]:
            node["relations"].append(relation)
            node["kind"] = "both"
        for key in ("title", "authors", "year", "venue", "doi"):
            if not node.get(key) and work.get(key):
                node[key] = work[key]
        return node_id
    nodes[node_id] = _network_node(work, kind, relation, retrieved_at, node_id)
    return node_id


def network(user_id: str, paper_id: str, limit: int = 25) -> dict:
    """Build a one-hop citation network from stored, verified metadata.

    Edges are created only where OpenAlex reports a citation relationship:
    stored `referenced_works` (seed cites a reference) and OpenAlex works
    filtered by `cites:<seed oa_id>` (a citing work cites the seed). Shared
    keywords, shared authors and topic overlap are never drawn as citations.

    The citing-works list is cached for 24 hours and consumes the existing
    per-user OpenAlex budget only on a cache miss. Failures are returned as
    section errors; references that are already stored remain visible.
    """
    paper = db.get_paper(paper_id, user_id)
    if not paper:
        raise KeyError(paper_id)
    limit = max(1, min(int(limit or 25), 25))

    refs = db.get_references(paper_id, user_id)
    sources = db.get_sources(paper_id, user_id)
    oa_source = next((s for s in sources if s["source"] == "openalex"), None)
    oa_payload = (oa_source or {}).get("data") or {}
    oa_id = (oa_payload.get("oa_id") or "").strip()
    seed_retrieved = (oa_source or {}).get("retrieved_at") or ""
    references_retrieved = refs[0]["retrieved_at"] if refs else ""

    errors = {}
    if not refs:
        errors["references"] = (
            "No stored reference list. Verify the paper with its DOI to fetch "
            "OpenAlex references.")
    if paper.get("is_demo"):
        errors["citing"] = (
            "Demo paper — no verified OpenAlex record is used for the network.")
    elif not oa_id:
        errors["citing"] = (
            "No stored OpenAlex record. Verify this paper with its DOI first.")

    citing = []
    citing_total = None
    citing_retrieved = ""
    citing_status = "unavailable"
    citing_cached = False

    if not errors.get("citing"):
        key = _cache_key("openalex_citing", oa_id, limit)
        hit = _cache_get(key)
        if hit:
            payload = hit["payload"]
            if isinstance(payload, dict):
                citing = payload.get("results") or []
                citing_total = payload.get("total")
            citing_retrieved = hit["retrieved_at"]
            citing_status = "ok"
            citing_cached = True
        else:
            try:
                consume_quota(user_id, "openalex")
            except QuotaExceeded as exc:
                errors["citing"] = str(exc)
            else:
                try:
                    fetched = openalex.fetch_citing_works(oa_id, limit=limit)
                except source_base.SourceError as exc:
                    errors["citing"] = str(exc)
                else:
                    citing = fetched.get("results") or []
                    citing_total = fetched.get("total")
                    citing_retrieved = _now()
                    citing_status = "ok"
                    _cache_put(key, "openalex",
                               {"results": citing, "total": citing_total},
                               citing_retrieved)

    seed_node = {
        "id": "seed",
        "kind": "seed",
        "title": paper.get("title") or "Untitled paper",
        "authors": paper.get("authors") or "",
        "year": paper.get("year"),
        "venue": paper.get("venue") or paper.get("journal_name") or "",
        "doi": source_base.clean_doi(paper.get("doi") or ""),
        "oa_id": oa_id,
        "source": "local record" + (" + OpenAlex" if oa_id else ""),
        "retrieved_at": seed_retrieved,
        "relation": "seed",
        "relations": ["seed"],
        "degree": 0,
    }
    nodes = {"seed": seed_node}
    edges = []
    edge_keys = set()

    def add_edge(source_id: str, target_id: str, edge_type: str,
                 label: str, retrieved_at: str):
        key = (source_id, target_id, edge_type)
        if key in edge_keys:
            return
        edge_keys.add(key)
        edges.append({
            "from": source_id,
            "to": target_id,
            "type": edge_type,
            "label": label,
            "source": "openalex",
            "retrieved_at": retrieved_at or "",
        })

    references_out = []
    for index, ref in enumerate(refs, start=1):
        linked = bool((ref.get("oa_id") or "").strip())
        node_id = ""
        if linked:
            node_id = _add_network_node(
                nodes, ref, "reference", "reference",
                ref.get("retrieved_at") or references_retrieved,
                f"reference-{index}")
            add_edge("seed", node_id, "cited", "Seed cites this work",
                     ref.get("retrieved_at") or references_retrieved)
        item = dict(ref)
        item["linked"] = linked
        item["node_id"] = node_id
        references_out.append(item)

    citing_out = []
    for index, work in enumerate(citing, start=1):
        node_id = _add_network_node(
            nodes, work, "citing", "citing", citing_retrieved,
            f"citing-{index}")
        add_edge(node_id, "seed", "cites", "This work cites the seed",
                 citing_retrieved)
        item = dict(work)
        item["linked"] = True
        item["node_id"] = node_id
        citing_out.append(item)

    for node in nodes.values():
        node["degree"] = 0
    for edge in edges:
        nodes[edge["from"]]["degree"] += 1
        nodes[edge["to"]]["degree"] += 1

    if errors:
        status = "partial" if (refs or citing or len(nodes) > 1) else "unavailable"
    elif edges:
        status = "ok"
    else:
        status = "empty"

    unlinked = sum(1 for r in references_out if not r["linked"])
    notes = []
    if len(refs) >= 25:
        notes.append("The stored reference list is capped at 25 by the "
                     "verification step.")
    if citing_total is not None and citing_total > len(citing_out):
        notes.append(f"OpenAlex reports {citing_total} citing works; showing "
                     f"the first {len(citing_out)} returned.")
    if unlinked:
        notes.append(f"{unlinked} stored reference(s) have no OpenAlex ID and "
                     "therefore no graph edge.")
    notes.append("Edges are only OpenAlex-reported citation relationships. "
                 "Shared keywords are never drawn as citations.")
    notes.append("Citing totals are provider counts, not independently "
                 "verified citation totals.")

    retrieved_at = max(
        [x for x in (seed_retrieved, references_retrieved, citing_retrieved) if x],
        default=None)
    return {
        "paper_id": paper_id,
        "seed": seed_node,
        "nodes": list(nodes.values()),
        "edges": edges,
        "references": references_out,
        "citing": citing_out,
        "counts": {
            "references": len(references_out),
            "references_linked": len(references_out) - unlinked,
            "citing": len(citing_out),
            "citing_total": citing_total,
            "nodes": len(nodes),
            "edges": len(edges),
        },
        "sections": {
            "references": {
                "status": "ok" if references_out else "empty",
                "source": "openalex",
                "retrieved_at": references_retrieved,
            },
            "citing": {
                "status": citing_status,
                "source": "openalex",
                "retrieved_at": citing_retrieved,
                "cached": citing_cached,
                "total": citing_total,
            },
        },
        "status": status,
        "errors": errors,
        "cached": {"citing": citing_cached},
        "retrieved_at": retrieved_at,
        "limits": {"references": 25, "citing": limit},
        "notes": notes,
    }


def _require_paper(paper_id: str, user_id: str):
    if paper_id and not db.get_paper(paper_id, user_id):
        raise ValueError("Linked paper not found")


def _pub_item(row) -> dict:
    item = dict(row)
    return item


def save_item(user_id: str, data: dict) -> dict:
    title = (data.get("title") or "").strip()
    if not title:
        raise ValueError("A title is required to save a source")
    doi = source_base.clean_doi(data.get("doi") or "")
    year = data.get("year")
    try:
        year = int(year) if year not in (None, "") else None
    except (TypeError, ValueError):
        year = None
    con = db.connect()
    try:
        existing = None
        if doi:
            existing = con.execute(
                "SELECT * FROM literature_items WHERE user_id = ? "
                "AND lower(doi) = lower(?)", (user_id, doi)).fetchone()
        if not existing:
            for row in con.execute(
                    "SELECT * FROM literature_items WHERE user_id = ? AND (year = ? "
                    "OR (year IS NULL AND ? IS NULL))", (user_id, year, year)):
                if _norm_title(row["title"]) == _norm_title(title):
                    existing = row
                    break
        if existing:
            out = _pub_item(existing)
            out["duplicate"] = True
            return out
        count = con.execute("SELECT COUNT(*) FROM literature_items WHERE user_id = ?",
                            (user_id,)).fetchone()[0]
        if count >= MAX_LIBRARY_ITEMS:
            raise ValueError(
                f"The library is limited to {MAX_LIBRARY_ITEMS} sources — "
                "remove some before adding more")
        _require_paper(data.get("paper_id") or "", user_id)
        item_id = uuid.uuid4().hex[:12]
        now = _now()
        with con:
            con.execute(
                "INSERT INTO literature_items(id,user_id,doi,title,authors,year,"
                "venue,abstract,url,source,external_id,retrieved_at,tags,notes,"
                "paper_id,created_by,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (item_id, user_id, doi, title, (data.get("authors") or "").strip(),
                 year, (data.get("venue") or "").strip(),
                 (data.get("abstract") or "").strip()[:20000],
                 (data.get("url") or "").strip(),
                 (data.get("source") or "manual").strip() or "manual",
                 (data.get("external_id") or "").strip(),
                 data.get("retrieved_at") or now,
                 (data.get("tags") or "").strip(), (data.get("notes") or "").strip(),
                 data.get("paper_id") or "", user_id, now, now))
    finally:
        con.close()
    out = get_item(item_id, user_id)
    out["duplicate"] = False
    return out


def list_items(user_id: str, q: str = "", paper_id: str = "") -> list:
    sql = ("SELECT l.*, (SELECT title FROM papers p WHERE p.id = l.paper_id "
           "AND p.user_id = l.user_id) AS paper_title "
           "FROM literature_items l WHERE l.user_id = ?")
    params = [user_id]
    if q:
        sql += (" AND (l.title LIKE ? OR l.authors LIKE ? OR l.venue LIKE ? "
                "OR l.doi LIKE ? OR l.tags LIKE ? OR l.notes LIKE ?)")
        params += [f"%{q}%"] * 6
    if paper_id:
        sql += " AND l.paper_id = ?"
        params.append(paper_id)
    sql += " ORDER BY l.created_at DESC"
    con = db.connect()
    try:
        return [_pub_item(r) for r in con.execute(sql, params)]
    finally:
        con.close()


def get_item(item_id: str, user_id: str):
    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM literature_items WHERE id = ? AND user_id = ?",
            (item_id, user_id)).fetchone()
        return _pub_item(row) if row else None
    finally:
        con.close()


def update_item(item_id: str, fields: dict, user_id: str) -> dict:
    allowed = {k: (str(v).strip() if isinstance(v, str) else v)
               for k, v in fields.items()
               if k in ("tags", "notes", "paper_id") and v is not None}
    if "paper_id" in allowed:
        _require_paper(allowed["paper_id"], user_id)
    con = db.connect()
    try:
        if not con.execute(
                "SELECT 1 FROM literature_items WHERE id = ? AND user_id = ?",
                (item_id, user_id)).fetchone():
            raise KeyError(item_id)
        if allowed:
            sets = ", ".join(f"{k} = ?" for k in allowed)
            with con:
                con.execute(
                    f"UPDATE literature_items SET {sets}, updated_at = ? "
                    "WHERE id = ? AND user_id = ?",
                    list(allowed.values()) + [_now(), item_id, user_id])
    finally:
        con.close()
    return get_item(item_id, user_id)


def delete_item(item_id: str, user_id: str) -> bool:
    con = db.connect()
    try:
        with con:
            cur = con.execute(
                "DELETE FROM literature_items WHERE id = ? AND user_id = ?",
                (item_id, user_id))
            con.execute(
                "UPDATE comparison_rows SET source_id = '' "
                "WHERE source_id = ? AND user_id = ?", (item_id, user_id))
        return cur.rowcount > 0
    finally:
        con.close()


# ---------------- comparison matrices ----------------

def _clean_columns(columns) -> list:
    if columns is None:
        return list(DEFAULT_COLUMNS)
    if not isinstance(columns, list):
        raise ValueError("Columns must be a list of labels")
    out, seen = [], set()
    for raw in columns[:12]:
        label = str(raw or "").strip()
        if not label:
            continue
        if len(label) > 60:
            raise ValueError("Column labels are limited to 60 characters")
        key = label.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(label)
    if not out:
        raise ValueError("A matrix needs at least one column")
    return out


def create_matrix(title: str, columns=None, actor: str = "",
                  user_id: str = "") -> dict:
    title = (title or "").strip()
    if not title:
        raise ValueError("A matrix title is required")
    cols = _clean_columns(columns)
    now = _now()
    mid = uuid.uuid4().hex[:12]
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO comparison_matrices(id,user_id,title,columns,created_by,"
                "created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                (mid, user_id, title[:200], json.dumps(cols), actor, now, now))
    finally:
        con.close()
    return get_matrix(mid, user_id)


def list_matrices(user_id: str) -> list:
    con = db.connect()
    try:
        rows = con.execute(
            "SELECT m.*, (SELECT COUNT(*) FROM comparison_rows r "
            "WHERE r.matrix_id = m.id AND r.user_id = m.user_id) AS row_count "
            "FROM comparison_matrices m WHERE m.user_id = ? "
            "ORDER BY m.updated_at DESC", (user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()


def get_matrix(matrix_id: str, user_id: str):
    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM comparison_matrices WHERE id = ? AND user_id = ?",
            (matrix_id, user_id)).fetchone()
        if not row:
            return None
        m = dict(row)
        m["columns"] = json.loads(m["columns"] or "[]")
        rows = con.execute(
            "SELECT * FROM comparison_rows WHERE matrix_id = ? AND user_id = ? "
            "ORDER BY position, rowid", (matrix_id, user_id)).fetchall()
        m["rows"] = []
        for r in rows:
            d = dict(r)
            d["values"] = json.loads(d["cell_values"] or "{}")
            m["rows"].append(d)
        return m
    finally:
        con.close()


def update_matrix(matrix_id: str, title=None, columns=None,
                  user_id: str = "") -> dict:
    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM comparison_matrices WHERE id = ? AND user_id = ?",
            (matrix_id, user_id)).fetchone()
        if not row:
            raise KeyError(matrix_id)
        sets, params = [], []
        if title is not None:
            t = str(title).strip()
            if not t:
                raise ValueError("A matrix title is required")
            sets.append("title = ?")
            params.append(t[:200])
        if columns is not None:
            sets.append("columns = ?")
            params.append(json.dumps(_clean_columns(columns)))
        if sets:
            with con:
                con.execute(
                    f"UPDATE comparison_matrices SET {', '.join(sets)}, "
                    "updated_at = ? WHERE id = ? AND user_id = ?",
                    params + [_now(), matrix_id, user_id])
    finally:
        con.close()
    return get_matrix(matrix_id, user_id)


def delete_matrix(matrix_id: str, user_id: str = "") -> bool:
    con = db.connect()
    try:
        with con:
            con.execute(
                "DELETE FROM comparison_rows WHERE matrix_id = ? AND user_id = ?",
                (matrix_id, user_id))
            cur = con.execute(
                "DELETE FROM comparison_matrices WHERE id = ? AND user_id = ?",
                (matrix_id, user_id))
        return cur.rowcount > 0
    finally:
        con.close()


def add_row(matrix_id: str, source_id: str = "", label: str = "",
            user_id: str = "") -> dict:
    matrix = get_matrix(matrix_id, user_id)
    if not matrix:
        raise KeyError(matrix_id)
    values = {}
    final_label = (label or "").strip()
    if source_id:
        item = get_item(source_id, user_id)
        if not item:
            raise ValueError("Saved source not found")
        final_label = final_label or item["title"]
        # Only real stored fields are prefilled — everything else stays blank.
        prefill = {
            "Authors": item.get("authors") or "",
            "Year": str(item["year"]) if item.get("year") is not None else "",
            "Venue": item.get("venue") or "",
        }
        values = {c: prefill[c] for c in matrix["columns"] if prefill.get(c)}
    if not final_label:
        final_label = "Untitled row"
    con = db.connect()
    try:
        position = con.execute(
            "SELECT COALESCE(MAX(position), -1) + 1 FROM comparison_rows "
            "WHERE matrix_id = ? AND user_id = ?", (matrix_id, user_id)).fetchone()[0]
        rid = uuid.uuid4().hex[:12]
        with con:
            con.execute(
                "INSERT INTO comparison_rows(id,user_id,matrix_id,source_id,label,"
                "cell_values,position,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                (rid, user_id, matrix_id, source_id, final_label[:300],
                 json.dumps(values), position, _now()))
            con.execute(
                "UPDATE comparison_matrices SET updated_at = ? "
                "WHERE id = ? AND user_id = ?", (_now(), matrix_id, user_id))
    finally:
        con.close()
    return get_matrix(matrix_id, user_id)


def update_row(row_id: str, values: dict, user_id: str = "") -> dict:
    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM comparison_rows WHERE id = ? AND user_id = ?",
            (row_id, user_id)).fetchone()
        if not row:
            raise KeyError(row_id)
        matrix = con.execute(
            "SELECT * FROM comparison_matrices WHERE id = ? AND user_id = ?",
            (row["matrix_id"], user_id)).fetchone()
        if not matrix:
            raise KeyError(row_id)
        columns = json.loads(matrix["columns"] or "[]")
        clean = {}
        for k, v in (values or {}).items():
            if k not in columns:
                continue
            clean[k] = str(v if v is not None else "").strip()[:2000]
        current = json.loads(row["cell_values"] or "{}")
        current.update(clean)
        with con:
            con.execute("UPDATE comparison_rows SET cell_values = ?, updated_at = ? "
                        "WHERE id = ? AND user_id = ?",
                        (json.dumps(current), _now(), row_id, user_id))
            con.execute(
                "UPDATE comparison_matrices SET updated_at = ? "
                "WHERE id = ? AND user_id = ?", (_now(), row["matrix_id"], user_id))
        matrix_id = row["matrix_id"]
    finally:
        con.close()
    return get_matrix(matrix_id, user_id)


def delete_row(row_id: str, user_id: str = "") -> bool:
    con = db.connect()
    try:
        row = con.execute(
            "SELECT matrix_id FROM comparison_rows WHERE id = ? AND user_id = ?",
            (row_id, user_id)).fetchone()
        if not row:
            return False
        with con:
            con.execute(
                "DELETE FROM comparison_rows WHERE id = ? AND user_id = ?",
                (row_id, user_id))
            con.execute(
                "UPDATE comparison_matrices SET updated_at = ? "
                "WHERE id = ? AND user_id = ?", (_now(), row["matrix_id"], user_id))
        return True
    finally:
        con.close()
