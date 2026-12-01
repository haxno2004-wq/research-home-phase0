# ARCHITECTURE

## Services (one machine, loopback only)

| Service | Port | Tech | Role |
|---|---|---|---|
| Command Center dashboard | 8501 | stdlib http.server | Module cards, task history, events, metrics |
| Command Center API | 8000 | FastAPI | `/health`, `/providers`, `/projects`, `/runs`, module run, `/ai/generate` |
| **Research Hub** | **8001** | **FastAPI + vanilla JS SPA** | Full research product (flagship) |
| Ops Desk | — | stdlib Python | Master + 4 sub-agents; reads health/API/SQLite/logs; only Sentinel self-heals |
| AI router | — | stdlib urllib | Ollama (optional) → Gemini → Groq → OpenRouter; no paid fallback |

## Research Hub structure

```
research_hub/
  app.py        FastAPI app: UI shell + /api/* JSON endpoints (session-protected);
                shell injects mtime-based asset versions (cache-busting)
  auth.py       scrypt password hashing, opaque sessions, username-or-email login
                (Phase 2/4a); invite-only registration, roles, CSRF helpers,
                login/registration throttling and admin audit (Phase 7)
  account.py    local ZIP export (data.json + stored versions) and
                password-confirmed account deletion (Phase 7)
  db.py         research domain storage (separate SQLite file)
  documents.py  document library domain layer + version history (Phase 2)
  storage.py    validated file storage outside web root (Phase 2)
  extract.py    local text extraction: DOCX/TXT-family (stdlib), PDF (pypdf);
                paragraphs with character offsets; honest unsupported errors
  textstore.py  extraction storage keyed to document version (stale detection)
  textproc.py   local lexical analysis: term + bigram ranking (stdlib, no AI)
  journals.py   journal recommendation engine (search -> merge -> score)
  literature.py discovery (Crossref/OpenAlex), 24 h cache + per-user quotas,
                saved library and comparison matrices (Phase 4b)
  homefeed.py   Research Home: OpenAlex recent-works feed, 6 h cache + refresh
                cooldown, validation/dedupe, private local follows (Phase 4c)
  orcid.py      ORCID public-record import: iD normalization + ISO 7064 checksum,
                consent-gated one-read fetch, honest parsing, stable-key dedupe
                and demo-safe linking (Phase 5; no OAuth tokens)
  similarity.py local shingle Jaccard + token cosine + passage matches (4b)
  writing.py    deterministic writing-quality indicators (4b)
  integrity.py  append-only authorship / AI-use declarations (4b)
  sources/      verified data-source adapters (Phase 3): base.py (SourceError,
                DOI cleaning, honest identification), crossref.py, openalex.py,
                doaj.py — independent modules, one contract
  static/
    index.html  SPA shell (sticky top masthead, tide workspace rail, global
                search, hash router, split auth screen)
    style.css   Evidence Desk design system (mineral/tide/coral palette,
                system-UI controls, Cambria reading titles, light/dark,
                responsive, print rules); earlier Atlas layers retained
    app.js      Research Home feed (Latest/Following, private follows, rail),
                top-nav/search/profile/mail/notification bindings,
                merged Papers & Submissions workspace, Literature & Integrity
                tabs (Discover/Library/Compare/Originality/Drafts), forms,
                kanban, timeline, portfolio, ORCID import consent dialog,
                verification, journal finder, admin console, account export/
                deletion, toasts
data/research_hub.db   papers, paper_events, users, sessions, documents,
                       document_versions, paper_sources, paper_references,
                       journal_recommendations, document_texts, literature_items,
                       search_cache, api_usage, comparison_matrices,
                       comparison_rows, similarity_runs, authorship_declarations,
                       followed_authors, orcid_imports, orcid_work_map,
                       submission_packs, invites, admin_audit, login_attempts
data/documents/        uploaded files (NOT web-served; authenticated downloads only)
```

### Data model (research_hub.db)
- `papers` — title, authors, year, venue, doi, status (16-stage lifecycle), journal_name,
  manuscript_id, submission/revision/decision/publication dates, notes, abstract,
  keywords, `is_demo` flag.
- `paper_events` — append-only history: created / status_change (from→to) / update;
  timestamp + actor on every row (actor = authenticated username since Phase 2).
- `users` — username, scrypt password hash, profile fields, `is_admin` role;
  invite-only registration after first-run setup (Phase 7).
- `sessions` — SHA-256 token digests, expiry, revocation; raw tokens never stored.
- `invites` — one-time invite digest, creator, note, expiry and used/revoked
  timestamps; raw codes are never stored (Phase 7).
- `admin_audit` — append-only admin action log (actor, action, target, detail,
  IP, timestamp); contains no manuscript content (Phase 7).
- `login_attempts` — hashed identifier/IP attempt keys with timestamps for the
  5-failure/15-minute login and 10/IP/hour registration throttles (Phase 7).
- `documents` — owner (user_id), optional paper link, folder/type/tags, current
  version, size, sha256, is_demo flag.
- `document_versions` — immutable per-version records (storage file, size, sha256,
  note, recorded by/at).
- `paper_sources` — one row per provider result (crossref/openalex/doaj, plus
  `orcid` provenance after Phase 5): payload, DOI/ISSN queried, retrieval date;
  a re-verify replaces the previous row for that source (Phase 3). Only
  `crossref`/`openalex` rows count as independent verification.
- `paper_references` — indexed reference list per paper (position, title, authors,
  year, doi, venue, OpenAlex id, source + retrieval date; Phase 3).
- `journal_recommendations` — one stored recommendation run per paper (terms,
  full payload with candidates/filters provenance, retrieval date; replaced on
  re-run, cascades with the paper; Phase 3).
- `document_texts` — locally extracted text + paragraph offsets, primary key
  `(document_id, version)`; a new version makes older text explicitly stale
  (Phase 4b).
- `literature_items` — saved sources with DOI/title/authors/year/venue/abstract,
  provider, external id, retrieval date, tags, notes, optional paper link;
  unique DOI index (Phase 4b).
- `search_cache` — SHA-256 cache key over provider + normalized query + limit,
  JSON payload, 24-hour expiry (Phase 4b).
- `api_usage` — per user/day/provider call counter enforcing the daily quota
  (Phase 4b).
- `comparison_matrices` / `comparison_rows` — user-editable columns and row
  payloads (`cell_values`, because `values` is reserved in SQLite); rows may
  reference a saved source; empty cells are never auto-filled (Phase 4b).
- `similarity_runs` — stored local comparison payload, compared document ids,
  highest combined score, actor + timestamp (Phase 4b).
- `authorship_declarations` — append-only statements with `ai_used`, tools,
  scope, actor + timestamp; the latest supersedes without deleting history
  (Phase 4b).
- `followed_authors` — private per-user list of OpenAlex author IDs with
  display name/ORCID/institution, unique `(user_id, openalex_id)`, max 20
  enforced in the feed layer; no public profile or follower-count tables
  (Phase 4c).
- `orcid_imports` — append-only attempt history per user: ORCID iD, timestamp,
  created/linked/skipped/total counts, status and honest message (Phase 5).
- `orcid_work_map` — stable `(user_id, orcid, work_key)` → paper mapping for
  safe re-imports; cascades with the paper; demo papers are never mapped
  (Phase 5).
- `submission_packs` — per-paper/per-attempt journal candidate, checklist,
  stored-metadata cover letter, optional declaration, status and actor/
  timestamp history; prior attempts are retained (Phase 6).

## Ops Desk (v0.10.0)

The Ops Desk is a separate stdlib-only package that monitors the Research Hub
without becoming part of the web process:

```
ops/
  cli.py        python -m ops: check, loop, status, incidents, ack/resolve,
                report, notify-test, prune, config
  runner.py     scheduler, due-state, SQLite lease, per-agent error backoff
  master.py     fingerprint dedupe, open/escalate/reopen, notify, resolve, digest
  agents/
    sentinel_agent.py  wraps research_hub.sentinel.run_check (only writer)
    security.py        defensive headers, cookies, CSRF, auth/role, exposure, TLS
    flow.py            SPA/assets, health, login, read-only APIs, CSRF logout
    data_guard.py      read-only schema/FK/orphan/backup/log-tail checks
  http.py       origin-locked urllib client, redirect refusal, TLS inspection
  store.py      data/ops.db: runs, incidents, notification attempts, audit
  notify.py     local JSONL default; ntfy/Telegram/webhook opt-in
  triage.py     optional free-tier advisory text, hard cap, never acts
  report.py     latest JSON/Markdown snapshot without paths or secrets
```

**State and trust boundaries.** `data/ops.db` is separate from
`data/research_hub.db`; it stores check names, sanitised detail, severities,
counts and audit rows only. The HTTP client is locked to the configured origin
and host allow-list, refuses cross-origin redirects and never disables TLS
verification. No agent edits code, schema, configuration or research data.
Sentinel is the only writer and remains bounded by its existing thresholds,
cooldown and daily restart cap.

**Decisions.** The master is deterministic: it fingerprints
`(agent, check, target)`, deduplicates repeat findings, opens/escalates/reopens,
auto-resolves after two healthy checks, applies the notification threshold and
re-notification window, and optionally sends a daily digest. AI triage is off by
default, capped, cached and advisory only - it never chooses or executes an
action. The default notification channel is a local JSONL log; external free
channels are opt-in and always mirrored locally.

**Scheduling.** Use one scheduler: `python -m ops check` from Task Scheduler
every five minutes, or `python -m ops loop` as a long-running service. A SQLite
lease prevents overlap. A failed agent retries after at most 120 seconds instead
of waiting its full interval. See `OPS_DESK.md`.

### Design rules
1. **Stdlib-first core** (Windows Smart App Control blocks numpy's DLL): only
   pure-Python dependencies (fastapi, uvicorn, apscheduler, pytest, httpx-for-tests).
2. **No fabricated data**: UI renders only API-stored facts; future-phase modules are
   explicit placeholders; demo data is flagged and isolated.
3. **Hub integration**: research metrics/events reach the Command Center through the
   module agent (`modules/research_saas/agent.py`); Command Center links to :8001.
4. **Loopback-only in development**; session authentication required for all
   API endpoints (Phase 2): scrypt password hashing, opaque hashed session
   tokens, HttpOnly + SameSite=Lax cookie, 7-day expiry. Phase 7 adds
   invite-only registration, admin/researcher roles, server-side `user_id`
   scoping, double-submit CSRF, throttling, security headers and an admin audit
   log. Secure flag + HSTS + TLS at deployment (Phase 9).
5. **Uploaded files** are validated (extension whitelist + magic-byte sniffing +
   25 MB cap), stored under `data/documents/` outside any web-served directory,
   and reachable only via authenticated download endpoints.
6. **Documents are processed locally (Phase 4b)**: text extraction, similarity,
   writing indicators and declarations run in-process with no external AI or
   storage service. Only a user-typed search phrase (Discover) or a DOI/ISSN
   (verification) leaves the machine. Extracted text is version-keyed so a new
   upload cannot silently reuse stale analysis.
7. **External API budgets are bounded (Phase 4b/4c)**: Discover responses are
   cached for 24 hours and the Research Home feed for 6 hours in SQLite; live
   calls are capped per user per provider per day, and the feed adds a
   15-minute manual-refresh cooldown. Provider failures are reported in the
   response — never replaced with guessed results.
8. **Feed data is validated before display (Phase 4c)**: OpenAlex records must
   pass date bounds, a 1900→today sanity check, `type:article|review`,
   `is_retracted:false` and a title check, then DOI/title dedupe. Future-dated
   or non-article provider records are dropped and counted. The UI labels
   "latest" as provider-indexed, not exhaustive or real-time. Google Scholar
   and ResearchGate are never scraped.
9. **ORCID import is consent-gated and provenance-only (Phase 5)**: only the
   checksum-validated iD is transmitted, one read per explicit consent, and no
   OAuth token/password is stored. Imported authors are never inferred; ORCID
   rows do not count as Crossref/OpenAlex verification. ORCID's public API
   licence is non-commercial with no continuous polling, so the integration is
   beta-only until reviewed/licensed for any revenue-generating launch.
10. **Operations are deterministic and scoped (v0.10.0)**: the Ops Desk is a
    separate stdlib package; the master and sub-agents are decision/read-only
    except for Sentinel's existing safe self-heal allow-list. HTTP checks are
    origin-locked, redirects cannot leave scope, TLS verification is never
    disabled, AI triage is advisory-only and off by default, and notifications
    default to a local log. No agent edits code, schema or research data.

## Future-proofing (already in place)
- Multi-tenant: `is_demo` flags demo rows and Phase 7 enforces per-user `user_id`
  scoping plus admin/researcher RBAC without a schema redesign (papers/events are
  the core entities). An organisation/team model remains post-beta.
- Journal integrations (Phase 3): live in `research_hub/sources/` as independent
  adapters with per-source terms in DATA_SOURCES.md (Crossref/OpenAlex/DOAJ
  active; add/remove freely).
- Publication/partner tiers: journal records will carry a `verification_level`
  (listed / verified / integrated / partner) — see Section 7 of the master prompt.
