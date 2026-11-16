# ARCHITECTURE

## Services (one machine, loopback only)

| Service | Port | Tech | Role |
|---|---|---|---|
| Command Center dashboard | 8501 | stdlib http.server | Module cards, task history, events, metrics |
| Command Center API | 8000 | FastAPI | `/health`, `/providers`, `/projects`, `/runs`, module run, `/ai/generate` |
| **Research Hub** | **8001** | **FastAPI + vanilla JS SPA** | Full research product (flagship) |
| AI router | — | stdlib urllib | Ollama (optional) → Gemini → Groq → OpenRouter; no paid fallback |

## Research Hub structure

```
research_hub/
  app.py        FastAPI app: UI shell + /api/* JSON endpoints
  db.py         research domain storage (separate SQLite file)
  static/
    index.html  SPA shell (sidebar, topbar, hash router)
    style.css   original design system (light/dark, responsive)
    app.js      views, forms, kanban, timeline, toasts (no frameworks)
data/research_hub.db   papers, paper_events (isolation from hub tables)
```

### Data model (research_hub.db)
- `papers` — title, authors, year, venue, doi, status (16-stage lifecycle), journal_name,
  manuscript_id, submission/revision/decision/publication dates, notes, `is_demo` flag.
- `paper_events` — append-only history: created / status_change (from→to) / update;
  timestamp + actor on every row. FK cascade on paper delete.

### Design rules
1. **Stdlib-first core** (Windows Smart App Control blocks numpy's DLL): only
   pure-Python dependencies (fastapi, uvicorn, apscheduler, pytest, httpx-for-tests).
2. **No fabricated data**: UI renders only API-stored facts; future-phase modules are
   explicit placeholders; demo data is flagged and isolated.
3. **Hub integration**: research metrics/events reach the Command Center through the
   module agent (`modules/research_saas/agent.py`); Command Center links to :8001.
4. **Loopback-only** until authentication ships (Phase 2).

## Future-proofing (already in place)
- Multi-tenant: `is_demo` pattern shows row-level flags; Phase 7 adds tenant/user
  columns + RBAC without schema redesign (papers/events are the core entities).
- Journal integrations (Phase 3): adapters will live in `research_hub/sources/`
  with per-source metadata registry (see DATA_SOURCES.md).
- Publication/partner tiers: journal records will carry a `verification_level`
  (listed / verified / integrated / partner) — see Section 7 of the master prompt.
