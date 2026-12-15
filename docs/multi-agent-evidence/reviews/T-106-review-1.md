# T-106 independent review — Research Home backend contract audit

## 1. Task ID

**T-106** — independent review by `product-architect` of the builder report
`.handoff/agents/backend-engineer/T-106.md` for task
`.handoff/tasks/T-106.json` (status `REVIEW`, assigned to `backend-engineer`).
This is a bounded review, not an approval. The builder report was read, not edited.
The builder report's SHA-256 recorded in `T-106.json` was not independently recomputed
(no shell in this review).

## 2. Work completed

I re-derived the claims in the builder report from source and compared them claim by
claim. No application code, tests, schema, configuration or builder file was edited.
The verification results are:

| # | Builder claim under review | Result | Evidence |
|---|---|---|---|
| 1 | Route table: paths, methods and handler line ranges for feed/summary/literature | **Correct.** All 14 rows match; no wrong method or path. | `research_hub/app.py:612-614`, `:964-1010`, `:1015-1054`; complete `@api.*` grep returns handlers only in `app.py`; `app.include_router(api)` at `:1326` |
| 2 | A router-level `current_user` dependency protects every `/api/*` route | **Correct.** | `research_hub/app.py:116` (`APIRouter(prefix="/api", dependencies=[Depends(current_user)])`) |
| 3 | Handler-level `Depends(current_user)` on the listed routes | **Correct.** Every listed handler has it. | `app.py:613`, `:965`, `:975`, `:981`, `:987`, `:996`, `:1007`, `:1016`, `:1021`, `:1026`, `:1031`, `:1036`, `:1042`, `:1051` |
| 4 | Public/unauthenticated routes are only setup, login, register, healthz and `/` | **Incomplete.** Omits `GET /api/auth/state` and `POST /api/auth/logout`. | `app.py:340-345`, `:414-418`; the other public routes at `:348`, `:367`, `:386`, `:569`, `:594` are correctly identified |
| 5 | CSRF double-submit on state-changing `/api/` calls | **Directionally correct but the predicate is incomplete.** The gate also requires a session cookie and applies only to POST/PUT/PATCH/DELETE; rejection is a 403 `JSONResponse`, not an `HTTPException`. | `app.py:95-96` (`has_session and method in ("POST","PUT","PATCH","DELETE") and path.startswith("/api/") and path not in CSRF_EXEMPT`), `:97-98` (`csrf_matches`), `:99-101` (403 detail), `:108-112` (cookie set); `auth.py:25`, `:456-461`; `static/app.js:28-31` |
| 6 | Missing-session status is set by `current_user` in `research_hub/auth.py` | **Wrong file.** `current_user` is in `app.py` and raises 401. | `app.py:60-65` (`HTTPException(status_code=401, detail="Not authenticated")`); `auth.py:488` defines `session_user`, which returns `None` when unauthenticated, but the 401 is raised in `app.py` |
| 7 | `CSRF_EXEMPT` membership was not read | **Unnecessary limitation.** Membership is visible and is exactly the three auth routes. | `app.py:43-45` (`/api/auth/setup`, `/api/auth/login`, `/api/auth/register`) |
| 8 | `GET /api/summary` route and per-user scoping | **Route/scoping correct; payload left unverified.** | `app.py:612-614`; `db.py:688-722` returns `total_papers`, `by_status`, `buckets`, `has_demo`, `upcoming_deadlines`, `recent_activity` |
| 9 | Literature save/list/update/delete routes and scoping at the call boundary | **Correct; SQL scoping now also verified, not merely assumed.** | `app.py:980-1010`; `literature.py:457-513` (save, duplicate handling), `:516-533` (list `WHERE l.user_id = ?`), `:547-568` (update `WHERE id = ? AND user_id = ?`), `:571-583` (delete `WHERE id = ? AND user_id = ?`) |
| 10 | No feed-specific save endpoint exists; the only create/save path is `POST /api/lit/library` | **Correct.** No `/api/feed/save` or `/api/feed/following/save` exists. | Complete route grep; `app.py:986-992`. Minor wording: PATCH/DELETE are also persistence routes, so “exactly one persistence route” should read “one create/save route”. |
| 11 | `latest` payload keys and `_present` additions | **Correct.** | `homefeed.py:287-295`; additions at `:207-221`; item `retrieved_at` at `:280-281`; `filtered_out` is sanitisation-only at `:273-278` |
| 12 | `following` payload keys | **Mostly correct; two difference statements are wrong.** Populated `following` *does* return `window_days`; zero-follows does *not* return `suggested_authors` or `usage`, so the “vice versa” clause is false. | Populated core keys `homefeed.py:345-346`; `_following_present` `:352-367`; zero-follows keys `:303-312` |
| 13 | Zero-follows key set and message | **Correct and appropriately exact.** | `homefeed.py:303-312` (keys as listed; `retrieved_at: None`, `errors: {}`, `message: "You are not following any researchers yet."`) |
| 14 | Cache key has no `user_id`; 6-hour TTL; 15-minute refresh cooldown; cached GET reports `cooldown_seconds: 0` | **Correct.** | `homefeed.py:27-28`; key `:59-61`, `:230-231`, `:316-317`; write TTL `:90-103`; GET hit `:233-234`, `:319-321`; refresh cooldown `:235-240`, `:322-327` |
| 15 | Stale fallback only with an unexpired cache row; expired row has no fallback; provider/quota errors are HTTP 200 with `errors` | **Correct.** | `homefeed.py:64-75`, `:283-285`, `:342-344`; error capture `:253-255`, `:270-271`, `:336-337` |
| 16 | Quota: personalized latest can consume up to 2 calls; broad latest 1; following 1 | **Wrong maximum.** A personalized latest with two queries that both return empty and no error runs the broad fallback, consuming a third call. | `homefeed.py:173-176`; `:246-268` (two query calls plus broad fallback at `:262-268`) |
| 17 | Per-user presentation after a cache hit | **Correct for `latest`.** `_present` recomputes `follows`, `suggested_authors`, `followed_count` and `usage`; `_following_present` re-reads the requesting user's follows. | `homefeed.py:179-221`; `:352-367` |
| 18 | Privacy observation: user-derived `queries` are stored in shared `search_cache` under a key without `user_id` | **Correct but incomplete.** The storage finding is accurate; the report omits that the same phrases are transmitted to OpenAlex as `search`, which is the more important trust boundary. | `homefeed.py:59-61`, `:116-140`, `:248-252`, `:287-297`; `DATA_SOURCES.md:70-73`; `ARCHITECTURE.md:189-190`; T-102 evidence `docs/multi-agent-evidence/builders/T-102-product-architect.md:466-473` |
| 19 | Test list in §2.10 is concrete and sufficient | **Concrete as a behaviour backlog, not sufficient as a Phase 1 delta.** It substantially duplicates existing tests and contains at least one wrong expected count. | `tests/test_research_hub.py:1196-1362`; `tests/test_phase7.py:77-106`, `:198-212`; see §2.5 below |
| 20 | Report format and “no code changed” statement | **Correct and explicit.** | Builder report headings 1–10; §4 and the opening paragraph state no code/tests/schema/config were changed |

**2.1 Route inventory (verified, no correction)**

The builder's route table is accurate. I independently confirmed:

- `GET /api/summary` → `db.summary(user["id"])` at `app.py:612-614`.
- `GET /api/feed` at `:1015-1017`; `POST /api/feed/refresh` at `:1020-1022`.
- `GET /api/feed/following` at `:1025-1027`; `POST /api/feed/following/refresh` at `:1030-1032`.
- `GET /api/feed/follows` at `:1035-1038`; `POST /api/feed/follows` at `:1041-1047`;
  `DELETE /api/feed/follows/{follow_id}` at `:1050-1054`.
- `GET /api/lit/library` at `:980-983`; `POST` at `:986-992`; `PATCH` at `:995-1003`;
  `DELETE` at `:1006-1010`; `GET /api/lit/usage` at `:974-977`;
  `POST /api/lit/search` at `:964-971`.

The complete `@api.*` inventory is declared only in `app.py`, and the router is mounted at
`:1326`. I found no feed-specific save endpoint. This part of the report can stand.

**2.2 Auth and CSRF: three concrete corrections**

1. **`current_user` is not in `auth.py`.** It is `app.py:60-65` and returns
   `HTTPException(status_code=401, detail="Not authenticated")`. The builder's own §2.2
   caveat sends implementers to `research_hub/auth.py` for a status that is already in
   `app.py`, in the same file it read. Test B1 can assert 401 directly.
2. **The CSRF gate is not only path-based.** `app.py:95` gates only when a session cookie
   is present (`has_session`) and the method is one of POST/PUT/PATCH/DELETE. A POST with
   no session cookie is not CSRF-checked; it reaches the router dependency and returns 401.
   A POST with a session cookie and no/mismatched token returns the 403 JSONResponse at
   `:99-101`. Tests B1/B2 must log in first, then test the token; otherwise a
   “CSRF missing” assertion will actually assert 401.
3. **The public route list is missing two routes.** `GET /api/auth/state` (`app.py:340-345`)
   and `POST /api/auth/logout` (`app.py:414-418`) are on `app`, not the router. The first is
   intentionally pre-auth; the second revokes a session and is CSRF-checked only when a
   session cookie is present. Neither is a feed route, but a complete inventory claim should
   not omit them.

The builder's CSRF cookie/header facts (`rh_csrf`, `X-CSRF-Token`, `app.js:28-31`) are
correct, as is the detail string at `app.py:100`.

**2.3 Latest vs following: two false difference statements**

The broad distinction is right: `latest` has `mode`, `queries`, `window_days`,
`filtered_out`, `suggested_authors` and `usage`; `following` has none of `mode`, `queries`
or `filtered_out`, and has no `suggested_authors` or `usage`. But two bullets in §2.6 are
wrong:

- **“`following` never does [return `window_days`]” is false.** The populated following
  payload includes `window_days` at `homefeed.py:345-346`. Only the zero-follows variant
  omits it (`:303-312`).
- **The “vice versa (`suggested_authors`, `usage`)” clause is false.** Neither following
  variant returns `suggested_authors` or `usage`. The zero-follows variant is actually the
  populated following payload **minus** `refresh_cooldown_minutes` and `window_days`; it
  adds no keys that the populated variant lacks (both always include `message` via
  `_following_present`, `:365-366`).

These are exactly the kind of asymmetry the acceptance criteria asked the report to get
right; they must be corrected before the frontend types are written.

**2.4 Cache, quota and privacy**

The 6-hour TTL, 15-minute cooldown, cache-hit behaviour, stale fallback and
“write only when `clean` is non-empty” claims are correct. Three issues remain:

- **Quota maximum is understated.** `_external` consumes one quota call per query
  (`homefeed.py:173-176`). A personalized latest request with two queries that both return
  empty and no error enters `mode = "broad-fallback"` (`:258-261`) and then runs the broad
  fetch at `:262-268`, consuming a **third** call. The report's “up to 2” and test E7's
  unconditional “2 queries → 2 calls” are therefore wrong unless the test fixes the
  precondition that at least one query returned an item (or an error). `DATA_SOURCES.md:58`
  also says “at most two calls”; that copy should be reconciled with the code or the
  fallback should be counted explicitly.
- **The cache is written under the pre-fallback key.** In the broad-fallback path, `key`
  was computed at `:230-231` from the original personalized queries and 60-day window, but
  the payload cached at `:296-297` has `mode: "broad-fallback"`, `queries: []` and
  `window_days: 14`. This is not a privacy leak, but it is an undocumented cache-shape
  nuance that a day-rollover or key-set test could trip over. The report does not mention it.
- **Privacy observation is accurate but incomplete.** Storing the derived `queries`
  plaintext in `search_cache` under a key without `user_id` is real (`homefeed.py:59-61`,
  `:287-297`). However, the report frames this only as an at-rest sharing question and
  omits the outbound boundary: those two-word phrases are sent to OpenAlex as `search`
  (`:248-252`). That egress is documented and accepted in `DATA_SOURCES.md:70-73` and was
  already flagged as broader than `ARCHITECTURE.md:189-190` and AGENTS.md constraint 5 in
  T-102 §I.3. T-106 should reference that boundary rather than leave a reader thinking the
  only privacy issue is the cache table. No code change is requested here.

The cache key is exactly `"feed:" + sha256(json.dumps({"kind": kind, **payload}, sort_keys=True))[:40]`
(`homefeed.py:59-61`): for `latest` the payload is `{"queries": [...], "today": "YYYY-MM-DD",
"window": 60|14}` and for `following` it is `{"ids": [...], "today": ..., "window": 180}`
(`:230-231`, `:316-317`). No `user_id` is present in either key. The TTL is six hours from
write (`:90-103`), and the refresh cooldown is 15 minutes (`:27-28`, `:235-240`,
`:322-327`).

The per-user presentation claim is sound, with one wording clarification: `_present`
recomputes `follows`, `suggested_authors`, `followed_count` and `usage` for the requester
(`homefeed.py:179-221`); `_following_present` re-reads the requester's follows and computes
`followed_count`/`message`, but never adds `suggested_authors` or `usage` (`:352-367`). The
cache row is shared, but these fields are not taken from it. The C4 test is a valid way to
prove that for `latest`; a following-cache test should assert only the follows/message
fields that endpoint actually exposes.

**2.5 Test-readiness assessment**

The §2.10 list is concrete in the sense that it names endpoints, expected keys and source
lines. It is not sufficient as a Phase 1 test plan because the builder did not read
`tests/test_research_hub.py` (a named input) and therefore cannot distinguish existing
coverage from missing coverage. Existing tests already cover:

- Feed sanity/dedupe: `tests/test_research_hub.py:1196-1211`.
- Demo papers never personalise: `:1214-1224`.
- Real-paper personalisation, filtering and suggestions: `:1226-1252`.
- Warm cache, refresh cooldown, quota usage and forced refresh: `:1255-1272`.
- Provider failure and stale-cache labelling / no-cache failure: `:1275-1299`.
- Follows CRUD, normalisation, duplicate, blank name, limit/deletion: `:1302-1334`.
- Zero-follows and populated following, author-id query and cache hit: `:1337-1351`.
- Unauthenticated feed endpoints returning 401: `:1354-1362`.
- Library save/dedupe/update/delete round-trip: `:1014-1030`.
- Cross-account papers/documents and library/comparison isolation:
  `tests/test_phase7.py:77-106`.
- Generic CSRF required/exempt behaviour: `tests/test_phase7.py:198-212`.

The genuine gaps the report should have isolated are: exact key sets for both feed shapes
and the zero-follows branch; API-level cross-user follow isolation and cross-user
delete/save attempts; shared-cache per-user presentation (C4); A's papers not steering B
(C5); summary cross-user isolation (missing entirely from the list); per-route CSRF for the
feed writes (the generic test uses `/api/papers`); expired-cache-then-failure (D6, distinct
from the existing deleted-cache test); quota-exceeded (D4); day rollover (E8); and the
empty-successful-refresh case where a good cache row exists but a successful empty fetch
returns an empty, non-stale payload. The list also contains a non-concrete A5 (“read
`db.summary` first”) and an A6 that omits the `duplicate: True` save behaviour already
covered by `:1014-1023`.

Specific test expectations to correct:

- B1: 401, from `app.py:60-65`; use a fresh client with no session cookie.
- B2: 403 only after a session exists; no-session POST is 401.
- B3: GET is outside the method set at `app.py:95`; no CSRF is required.
- E7: “2 queries → 2 calls” only when the mocked provider returns at least one item (or an
  error) for at least one query; otherwise the broad fallback makes 3.
- A5: `db.summary` keys are known (`db.py:718-720`); make it a concrete key snapshot.
- A6: include `duplicate: True` on a repeat save (`literature.py:481-484`).

The builder honestly flagged existing-test coverage as unknown and the summary/save field
lists as unverified. That honesty is good, but those facts were inside named input documents
(`tests/test_research_hub.py`, `research_hub/db.py`, `research_hub/app.py` model block), so
they should not remain unknown in a test-readiness audit. The report's §8.1 attributes the
gaps to an “8-call limit”; `T-106.json` contains no such budget. If the limit came from the
execution harness, name it; if it was self-imposed, it is not a valid reason to skip named
inputs. The `LitSaveIn` fields are
`title`, `authors`, `year`, `venue`, `doi`, `abstract`, `url`, `source`, `external_id`,
`retrieved_at`, `tags`, `notes`, `paper_id` (`app.py:216-229`; `title` required);
`FollowIn` fields are `openalex_id`, `display_name`, `orcid`, `institution`
(`app.py:287-291`). The frontend needs the mapping from a feed item to `LitSaveIn`; the
report does not provide it.

## 3. Files inspected

| File | Lines / method | Purpose |
|---|---|---|
| `.handoff/tasks/T-106.json` | full | Contract, acceptance criteria, restricted paths |
| `.handoff/agents/backend-engineer/T-106.md` | full | Report under review; headings and claims |
| `AGENTS.md` | provided in session context | Constraints (zero cost, privacy, loopback, tests, handoff) |
| `research_hub/app.py` | `1-150`, `205-299`, `340-425`, `555-654`, `955-1084`, `1288-1327`; grep `@app.*`, `@api.*` | Router, middleware, models, routes, summary, feed, literature, feed routes |
| `research_hub/homefeed.py` | full `1-436` | Feed, cache, cooldown, presentation, follows, privacy boundary |
| `research_hub/literature.py` | `450-594`; grep definitions | Save/list/update/delete scoping and duplicate behaviour |
| `research_hub/db.py` | `688-722` | `summary` payload keys; user scoping |
| `research_hub/auth.py` | `448-472`, `484-513`; grep cookie/session symbols | CSRF helpers, cookie names, `session_user` |
| `research_hub/static/app.js` | `22-43` | CSRF header convention and 401 handling |
| `tests/test_research_hub.py` | `30-104`, `1005-1044`, `1140-1362`; grep | Fixtures, existing feed/follows/library/CSRF coverage |
| `tests/test_phase7.py` | `55-119`, `190-249`; grep | Cross-account isolation, CSRF, auth status |
| `tests/conftest.py` | full | Temp-DB fixture |
| `research_hub/journals.py` | `1-55` | Confirms `build_queries` yields two-word phrases |
| `research_hub/textproc.py` | `30-53` | Confirms `bigrams` is two-word phrase extraction |
| `ARCHITECTURE.md` | `188-222`; grep | Feed/cache/quota/privacy invariants |
| `DATA_SOURCES.md` | `50-77` | OpenAlex feed policy, cache/quota, transmitted phrases |
| `SECURITY_AND_COMPLIANCE.md` | `48-72` | Local-processing and transmission boundary |
| `docs/design/research-home/HOMEPAGE_DESIGN_BRIEF.md` | grep excerpts | Phase 1 feed/save/refresh expectations |
| `docs/multi-agent-evidence/builders/T-102-product-architect.md` | `455-489` | Prior privacy boundary finding (egress and K7) |
| `scripts/agent_handoff.py` | `55-124`, `230-319` | Report heading/path validation rules |

Not inspected: `research_hub/sources/openalex.py`, the full `research_hub/db.py`
migrations, the full test suite outside the two files above, and the full design brief. No
`.env*`, `data/documents/**` or `data/*.db` file was read.

## 4. Files changed

- `.handoff/agents/product-architect/T-106-review.md` — this review only.

No application code, test, schema, migration, configuration or builder report was edited.
The builder's file was read, not modified.

## 5. Decisions made

1. **Verdict: FINDINGS, not approval.** The route inventory and the core cache/per-user
   analysis are accurate, but the report contains material auth/CSRF and payload-difference
   errors and did not read several named input documents. The orchestrator owns the status
   decision.
2. **Severity split used:** *Blocking* = must be corrected before the report can be accepted
   as the Phase 1 backend contract; *Major* = correct before frontend integration or before
   the test plan is implemented; *Minor* = wording/evidence cleanup.
3. **Do not rewrite the whole report.** The route table, zero-follows key set, cache/TTL,
   stale fallback and no-feed-save-endpoint findings are sound and should be preserved.
4. **The test plan must become a delta, not a clean-room list.** A substantial portion of
   A–E already exists; the report should mark each item “exists / extend / new” and focus on
   the genuine gaps listed in §2.5.
5. **Privacy: keep the cache observation, add the egress boundary.** No storage change or
   new endpoint is proposed. The outbound two-word phrases are already documented in
   `DATA_SOURCES.md` and owned by T-102 §I.3; T-106 should cross-reference that rather than
   imply the cache is the only privacy issue.
6. **No new endpoint, field, package or infrastructure.** The report correctly avoids
   inventing a feed save route or schema fields; this must stay true in the revision.
7. **No test command was run.** The review was static, per the review constraints. No green
   test claim is made.

## 6. Tests executed

**None.** No shell, no `pytest`, no TestClient, no browser and no live app were used in this
review. The builder also reports no tests executed; I did not independently confirm that by
running any.

## 7. Actual test results

**No test results.** There is no pass/fail evidence to report. The claims above are source
readings with file:line citations, not runtime observations. The static checks that were
performed were route/method re-derivation, payload-key inspection, cache/cooldown tracing,
SQL scoping inspection, and test-file coverage comparison.

## 8. Limitations

1. **Static review only.** No runtime exercise of `/api/feed`, `/api/feed/following`, the
   refresh cooldown, cache expiry, quota exhaustion, CSRF, or browser behaviour.
2. **Provider internals not read.** `research_hub/sources/openalex.py` was not inspected, so
   the exact `SourceError`/return shapes are assessed only at the call boundary in
   `homefeed.py`.
3. **Database DDL not read.** The `search_cache` table definition was not read; the column
   names are taken from the SQL in `homefeed.py:90-103` and `:64-75`. No live DB was opened.
4. **Test coverage is sampled.** I read the relevant sections of `tests/test_research_hub.py`
   and `tests/test_phase7.py`; other test files may contain additional coverage. The grep
   for feed/follow terms found the listed tests, but I did not run the suite.
5. **Builder report hash not verified.** `T-106.json` records a SHA-256; I did not recompute
   it.
6. **Handoff validator not run.** `scripts/agent_handoff.py` was inspected but not executed;
   the builder report's headings appear correct, but this review does not certify validator
   output.
7. **Privacy egress conclusion is documentary.** It relies on `DATA_SOURCES.md:70-73`,
   `ARCHITECTURE.md:189-190` and T-102 §I.3, not on a captured network request.
8. **Line numbers are current as read.** A subsequent code change would shift them; the
   review does not pin a commit hash.

## 9. Dependencies

- **Orchestrator:** decides whether T-106 is accepted, returned for correction, or accepted
  with recorded evidence gaps; runs the handoff validator.
- **Backend-engineer:** must correct the auth/CSRF citations, the two false payload-difference
  bullets, the quota maximum/E7 expectation, and either read the named test/db/literature/
  provider inputs or explicitly narrow the report's claims.
- **Frontend Phase 1:** depends on the corrected latest-vs-following contract and the CSRF
  facts; must not treat `latest` and `following` as one type, and must not expect `usage` or
  `suggested_authors` on `following`.
- **Privacy owner acknowledgement:** T-102 §I.3 / K7 covers the outbound two-word phrases;
  T-106 should link to it. No new privacy decision is made here.
- **No schema migration, new provider, paid service or infrastructure dependency** is
  implied or proposed.

## 10. Recommended next action

**FINDINGS — not approved by this reviewer; the orchestrator decides.**

Blocking items:

1. **Read the named inputs or narrow the claim.** `tests/test_research_hub.py`,
   `research_hub/db.py`, `research_hub/literature.py`, `research_hub/sources/openalex.py`
   and `ARCHITECTURE.md` are in T-106's `input_documents` but were not read. The §2.10 list
   therefore duplicates substantial existing coverage and cannot be called the tests
   “required” before Phase 1. Either read them and republish §2.10 as an
   exists/extend/new delta, or explicitly downgrade the deliverable to a partial contract
   audit and record the test gap.
2. **Correct the auth/CSRF facts.** Cite `current_user` at `app.py:60-65` (401), the
   `has_session`/method predicate at `app.py:95`, the 403 JSONResponse at `:99-101`, the
   exact `CSRF_EXEMPT` membership at `:43-45`, and add `GET /api/auth/state` (`:340`) and
   `POST /api/auth/logout` (`:414`) to the non-router-protected list. Rewrite B1/B2 so a
   no-session POST asserts 401, not 403.
3. **Correct the latest/following difference table.** Populated `following` returns
   `window_days`; zero-follows is the populated shape minus `refresh_cooldown_minutes` and
   `window_days`; neither following variant has `suggested_authors` or `usage`. Remove the
   “vice versa” clause and the “never window_days” claim.
4. **Correct the quota maximum and E7.** Personalized latest can consume 3 calls when the
   two queries return empty and the broad fallback runs (`homefeed.py:246-268`); E7 must
   state its provider-return precondition, and the `DATA_SOURCES.md:58` “at most two”
   copy should be reconciled.
5. **Make the summary/save contract concrete or explicitly defer it.** If the report is to
   cover payload fields, list the `db.summary` keys (`db.py:718-720`) and the `LitSaveIn`
   mapping (`app.py:216-229`), including the `duplicate: True` save result
   (`literature.py:481-484`). If this is out of scope, say so and do not claim payload
   coverage.

Non-blocking follow-ups:

- Extend the privacy observation with the outbound two-word phrase transmission
  (`homefeed.py:248-252`; `DATA_SOURCES.md:70-73`; T-102 §I.3).
- Add the empty-successful-refresh behaviour (good cache row, successful empty fetch →
  empty non-stale response) to the frontend states/tests.
- Note the broad-fallback cache key/payload window mismatch (`homefeed.py:230-231` vs
  `:296-297`).
- Reword “exactly one persistence route” to “one create/save route”.
- Correct the `app.py:99` status citation to `:99-101` and call it `JSONResponse`, not
  `HTTPException`.
- Reconsider “cooldown is only visible on the refresh POST”: `retrieved_at` and
  `refresh_cooldown_minutes` are also in the GET payload, so a client can derive elapsed
  time; the safe recommendation remains to read the refresh response.

Recommended sequence: return to `backend-engineer` for the five blocking corrections,
then perform a short independent re-review of the changed sections. Frontend Phase 1 can
start on the route inventory and the core latest payload, but must not code the
following/save/refresh contract until items 2–4 are corrected.
