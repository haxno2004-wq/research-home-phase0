"""Local similarity / originality estimate (Phase 4b).

Deterministic, stdlib-only comparison of a manuscript against documents the
user selected from their own library. Nothing is sent anywhere.

Method (stated in the UI exactly like this):
- 5-word shingle Jaccard similarity (overlap of exact 5-word sequences);
- token-frequency cosine similarity;
- paragraph-level matches located through a token index and confirmed with
  shingle containment, reported with paragraph offsets.

This is a similarity estimate against the selected documents only. It is
NOT a plagiarism determination and makes no claim about the wider web or
any licensed corpus.
"""
import json
import math
import re
import uuid
from collections import Counter
from datetime import datetime, timezone

from research_hub import db, documents, textstore

SHINGLE_SIZE = 5
MAX_TOKENS = 100_000
MIN_TOKENS = 25
PASSAGE_MIN_CHARS = 80
PASSAGE_SCORE_MIN = 0.30
MAX_PASSAGES = 25
MAX_TARGETS = 10

_TOKEN = re.compile(r"[a-z0-9]+")

DISCLAIMER = ("Similarity estimate — not a plagiarism determination. It compares "
              "only the documents selected here; it does not search the web or "
              "any licensed plagiarism corpus.")

METHOD = ("Local, deterministic: 5-word shingle Jaccard + token cosine, "
          "with paragraph-level matches confirmed by shingle containment.")


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def tokens(text: str) -> list:
    return _TOKEN.findall((text or "").lower())


def _shingles(toks: list, k: int = SHINGLE_SIZE) -> set:
    if len(toks) < k:
        return set()
    return {" ".join(toks[i:i + k]) for i in range(len(toks) - k + 1)}


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _cosine(ca: Counter, cb: Counter) -> float:
    if not ca or not cb:
        return 0.0
    dot = sum(v * cb.get(k, 0) for k, v in ca.items())
    na = math.sqrt(sum(v * v for v in ca.values()))
    nb = math.sqrt(sum(v * v for v in cb.values()))
    return dot / (na * nb) if na and nb else 0.0


def _paragraphs_of(doc: dict) -> list:
    """Stored paragraphs with offsets; fall back to splitting the text."""
    paras = doc.get("paragraphs") or []
    if paras:
        return [p for p in paras if (p.get("text") or "").strip()]
    out, cursor = [], 0
    for i, block in enumerate(re.split(r"\n\s*\n", doc.get("text") or "")):
        block = block.strip()
        if not block:
            continue
        out.append({"index": i, "start": cursor, "end": cursor + len(block),
                    "text": block, "page": None})
        cursor += len(block) + 2
    return out


def _preview(text: str, limit: int = 320) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def _target_index(paras: list):
    """token -> [paragraph positions] for cheap candidate lookup."""
    index = {}
    for pos, p in enumerate(paras):
        for tok in set(tokens(p["text"])):
            index.setdefault(tok, []).append(pos)
    return index


def _containment(src_sh: set, tgt_sh: set) -> float:
    if not src_sh or not tgt_sh:
        return 0.0
    return len(src_sh & tgt_sh) / len(src_sh)


def _passage_matches(source_paras: list, target: dict, target_paras: list,
                     target_index: dict) -> list:
    matches = []
    for sp in source_paras:
        stext = sp.get("text") or ""
        if len(stext) < PASSAGE_MIN_CHARS:
            continue
        stoks = tokens(stext)
        if len(stoks) < 12:
            continue
        src_sh = _shingles(stoks, 4)
        if not src_sh:
            continue
        counts = Counter()
        for tok in set(stoks):
            for pos in target_index.get(tok, ()):
                counts[pos] += 1
        best = None
        for pos, _ in counts.most_common(6):
            tp = target_paras[pos]
            ttoks = tokens(tp.get("text") or "")
            if len(ttoks) < 12:
                continue
            score = _containment(src_sh, _shingles(ttoks, 4))
            if best is None or score > best[1]:
                best = (pos, score, ttoks)
        if best and best[1] >= PASSAGE_SCORE_MIN:
            pos, score, _ = best
            tp = target_paras[pos]
            matches.append({
                "document_id": target["id"],
                "document_title": target["title"],
                "source_paragraph": sp.get("index"),
                "source_start": sp.get("start"),
                "source_end": sp.get("end"),
                "source_text": _preview(stext),
                "target_paragraph": tp.get("index"),
                "target_start": tp.get("start"),
                "target_end": tp.get("end"),
                "target_text": _preview(tp.get("text") or ""),
                "score_pct": round(100 * score, 1),
            })
    matches.sort(key=lambda m: (-m["score_pct"], m["document_id"],
                                m["source_paragraph"] or 0))
    return matches


def compare(source: dict, targets: list) -> dict:
    """Compare one extracted document against extracted targets."""
    stoks_all = tokens(source.get("text") or "")
    warnings = []
    if len(stoks_all) < MIN_TOKENS:
        raise ValueError(
            f"This document has only {len(stoks_all)} words of extracted text — "
            f"at least {MIN_TOKENS} are needed for a meaningful comparison")
    if len(stoks_all) > MAX_TOKENS:
        warnings.append(
            f"Only the first {MAX_TOKENS:,} words were compared "
            f"({len(stoks_all):,} words extracted).")
        stoks_all = stoks_all[:MAX_TOKENS]
    src_sh = _shingles(stoks_all)
    src_counts = Counter(stoks_all)
    source_paras = _paragraphs_of(source)
    if not source_paras:
        source_paras = [{"index": 0, "start": 0, "end": len(source.get("text") or ""),
                         "text": source.get("text") or "", "page": None}]

    compared, all_passages = [], []
    for target in targets:
        ttoks_all = tokens(target.get("text") or "")
        if len(ttoks_all) < MIN_TOKENS:
            warnings.append(
                f"\"{target['title']}\" has fewer than {MIN_TOKENS} words of "
                "extracted text and was scored 0.")
            compared.append({
                "document_id": target["id"], "title": target["title"],
                "jaccard_pct": 0.0, "cosine_pct": 0.0, "combined_pct": 0.0,
                "tokens": len(ttoks_all), "matched_passages": 0,
                "note": "Too little extracted text to compare",
            })
            continue
        if len(ttoks_all) > MAX_TOKENS:
            ttoks_all = ttoks_all[:MAX_TOKENS]
        tgt_sh = _shingles(ttoks_all)
        jac = _jaccard(src_sh, tgt_sh)
        cos = _cosine(src_counts, Counter(ttoks_all))
        combined = 0.5 * jac + 0.5 * cos
        target_paras = _paragraphs_of(target)
        matches = _passage_matches(source_paras, target, target_paras,
                                   _target_index(target_paras))
        all_passages.extend(matches)
        compared.append({
            "document_id": target["id"], "title": target["title"],
            "jaccard_pct": round(100 * jac, 1),
            "cosine_pct": round(100 * cos, 1),
            "combined_pct": round(100 * combined, 1),
            "tokens": len(ttoks_all),
            "matched_passages": len(matches),
            "note": "",
        })

    compared.sort(key=lambda c: (-c["combined_pct"], c["title"].lower()))
    all_passages.sort(key=lambda m: (-m["score_pct"], m["document_id"],
                                     m.get("source_paragraph") or 0))
    top = compared[0] if compared else None
    return {
        "overall_pct": top["combined_pct"] if top else 0.0,
        "jaccard_pct": top["jaccard_pct"] if top else 0.0,
        "cosine_pct": top["cosine_pct"] if top else 0.0,
        "closest_document": top["title"] if top else "",
        "compared": compared,
        "passages": all_passages[:MAX_PASSAGES],
        "passage_total": len(all_passages),
        "source_tokens": len(stoks_all),
        "warnings": warnings,
        "method": METHOD,
        "disclaimer": DISCLAIMER,
    }


def _load(user_id: str, doc_id: str, warnings: list):
    doc = documents.get_document(user_id, doc_id)
    if not doc:
        raise KeyError(doc_id)
    ext = textstore.get_extraction(user_id, doc_id)
    if not ext:
        raise ValueError(
            f"\"{doc['title']}\" has no extracted text yet — open Documents and "
            "run text extraction first")
    if ext.get("stale"):
        raise ValueError(
            f"\"{doc['title']}\" has a newer version than its extracted text — "
            "re-run extraction first")
    if ext.get("warnings"):
        warnings.extend(f"{doc['title']}: {w}" for w in ext["warnings"])
    return {"id": doc_id, "title": doc["title"], "version": doc["version"],
            "text": ext["text"], "paragraphs": ext["paragraphs"],
            "char_count": ext["char_count"]}


def run(user_id: str, doc_id: str, target_ids: list, actor: str = "") -> dict:
    """Run and store a local similarity check."""
    warnings = []
    source = _load(user_id, doc_id, warnings)
    clean_ids = []
    for tid in target_ids or []:
        tid = (tid or "").strip()
        if tid and tid != doc_id and tid not in clean_ids:
            clean_ids.append(tid)
    if not clean_ids:
        raise ValueError("Select at least one other document to compare against")
    if len(clean_ids) > MAX_TARGETS:
        raise ValueError(f"Compare against at most {MAX_TARGETS} documents at once")
    targets = []
    errors = {}
    for tid in clean_ids:
        try:
            targets.append(_load(user_id, tid, warnings))
        except KeyError:
            errors[tid] = "Document not found"
        except ValueError as exc:
            errors[tid] = str(exc)
    if not targets:
        raise ValueError("None of the selected documents has extracted text yet")
    result = compare(source, targets)
    result["warnings"] = warnings + result["warnings"]
    result["errors"] = errors
    result["document"] = {"id": source["id"], "title": source["title"],
                          "version": source["version"],
                          "char_count": source["char_count"]}
    result["run_id"] = uuid.uuid4().hex[:12]
    result["created_at"] = _now()
    con = db.connect()
    try:
        with con:
            con.execute(
                "INSERT INTO similarity_runs(id,user_id,document_id,compared_ids,"
                "overall,payload,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (result["run_id"], user_id, doc_id, json.dumps(clean_ids),
                 result["overall_pct"], json.dumps(result), actor,
                 result["created_at"]))
    finally:
        con.close()
    return result


def latest(user_id: str, doc_id: str):
    documents.get_document(user_id, doc_id)  # ownership check
    con = db.connect()
    try:
        row = con.execute(
            "SELECT payload FROM similarity_runs WHERE document_id = ? AND user_id = ? "
            "ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (doc_id, user_id)).fetchone()
        return json.loads(row["payload"]) if row else None
    finally:
        con.close()


def history(doc_id: str, limit: int = 10, user_id=None) -> list:
    con = db.connect()
    try:
        sql = ("SELECT id, compared_ids, overall, created_by, created_at "
               "FROM similarity_runs WHERE document_id = ?")
        params = [doc_id]
        if user_id is not None:
            sql += " AND user_id = ?"
            params.append(user_id)
        params.append(limit)
        rows = con.execute(
            sql + " ORDER BY created_at DESC, rowid DESC LIMIT ?", params).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["compared_ids"] = json.loads(d["compared_ids"] or "[]")
            out.append(d)
        return out
    finally:
        con.close()
