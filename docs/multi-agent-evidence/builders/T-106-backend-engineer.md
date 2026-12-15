# T-106 — Backend contract and test-readiness audit (Research Home feed) — revision 2

**No code, test, schema or configuration file was changed in this task.** The only file
written is this report. This revision responds to
`.handoff/agents/product-architect/T-106-review.md` (five blocking corrections, all
applied) and replaces the previous draft in place.

## 1. Task ID

**T-106** — Backend contract and test-readiness audit for the Research Home feed
(`.handoff/tasks/T-106.json`, status `REVIEW`, assigned to `backend-engineer`).

Revision 2, after independent review by `product-architect`
(`.handoff/agents/product-architect/T-106-review.md`, verdict **FINDINGS**, not
approval). Scope: route methods, authentication, CSRF, per-user scoping,
latest-vs-following payloads, cache/cooldown/quota behaviour, and the test delta required
before Phase 1 frontend integration. Read-only: no implementation.

## 2. Work completed

### 2.1 Route inventory (verified against source)

All routed API handlers are declared in `research_hub/app.py`, and the single router is
mounted at `research_hub/app.py:1326` (`app.include_router(api)`). The router carries a
global authentication dependency (`research_hub/app.py:116`):

```python
api = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
```

so every `/api/*` route below is authenticated at router level, in addition to the
per-handler `user=Depends(current_user)`.

| # | Method | Path | Handler (evidence) | Auth | CSRF |
|---|--------|------|--------------------|------|------|
| 1 | GET | `/api/summary` | `summary` — `app.py:612-614` | Router dep `:116`; handler `Depends(current_user)` | No (GET is outside the gate's method set, `app.py:95`) |
| 2 | GET | `/api/feed` | `research_feed` — `app.py:1015-1017` | Router dep `:116`; handler `Depends(current_user)` | No (GET) |
| 3 | POST | `/api/feed/refresh` | `research_feed_refresh` — `app.py:1020-1022` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present (`app.py:95-101`) |
| 4 | GET | `/api/feed/following` | `research_feed_following` — `app.py:1025-1027` | Router dep `:116`; handler `Depends(current_user)` | No (GET) |
| 5 | POST | `/api/feed/following/refresh` | `research_feed_following_refresh` — `app.py:1030-1032` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present |
| 6 | GET | `/api/feed/follows` | `research_feed_follows` — `app.py:1035-1038` | Router dep `:116`; handler `Depends(current_user)` | No (GET) |
| 7 | POST | `/api/feed/follows` | `research_feed_follow` — `app.py:1041-1047` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present |
| 8 | DELETE | `/api/feed/follows/{follow_id}` | `research_feed_unfollow` — `app.py:1050-1054` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present |
| 9 | GET | `/api/lit/library` | `lit_library` — `app.py:980-983` | Router dep `:116`; handler `Depends(current_user)` | No (GET) |
| 10 | POST | `/api/lit/library` | `lit_save` — `app.py:986-992` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present |
| 11 | PATCH | `/api/lit/library/{item_id}` | `lit_update` — `app.py:995-1003` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present |
| 12 | DELETE | `/api/lit/library/{item_id}` | `lit_delete` — `app.py:1006-1010` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present |
| 13 | GET | `/api/lit/usage` | `lit_usage` — `app.py:974-977` | Router dep `:116`; handler `Depends(current_user)` | No (GET) |
| 14 | POST | `/api/lit/search` | `lit_search` — `app.py:964-971` | Router dep `:116`; handler `Depends(current_user)` | Yes, when a session cookie is present |

**Public (non-router) routes**, declared on `app` with no authentication dependency:

- `GET /api/auth/state` — `app.py:340-345` (pre-auth state probe; returns
  `setup_required`, `authenticated`, and `auth.public_user(user)` or `None`).
- `POST /api/auth/setup` — `app.py:348-364` (first-run only; 409 after setup).
- `POST /api/auth/login` — `app.py:367-383`.
- `POST /api/auth/register` — `app.py:386-411` (invite-only).
- `POST /api/auth/logout` — `app.py:414-418` (revokes the session cookie and deletes it;
  public, but **CSRF-gated when a session cookie is present**, because logout is not in
  `CSRF_EXEMPT`; see §2.2).
- `GET /healthz` — `app.py:569`; `GET /` — `app.py:594`.

The previous revision's "only setup/login/register/healthz/root" list was incomplete;
`auth/state` and `auth/logout` are now included.

### 2.2 Authentication and CSRF — corrected facts

**Authentication.** `current_user` is defined in `app.py:60-65`, not in `auth.py`:

```python
def current_user(request: Request):
    """Session dependency — 401 unless a valid, unexpired cookie is present."""
    user = auth.session_user(request.cookies.get(auth.SESSION_COOKIE, ""))
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user
```

`auth.session_user` (`auth.py:488-501`) returns `None` for a missing/revoked/expired
session; the 401 is raised by `app.py:64`. A request with no session therefore reaches
the router dependency and returns **401**, not 403.

**CSRF gate.** `app.py:89-113`:

- `method = request.method.upper()`, `path = request.url.path`,
  `has_session = bool(request.cookies.get(auth.SESSION_COOKIE, ""))` — `app.py:92-94`.
- Predicate at `app.py:95-96`:
  `has_session and method in ("POST", "PUT", "PATCH", "DELETE") and path.startswith("/api/") and path not in CSRF_EXEMPT`.
- Token comparison `auth.csrf_matches(cookie, header)` — `app.py:97-98`;
  `auth.py:460-461` (`hmac.compare_digest`, both values non-empty).
- Rejection is a **`JSONResponse` with status 403**, not an `HTTPException` —
  `app.py:99-101`, detail
  `"CSRF token missing or invalid — reload the page and try again"`.
- The `rh_csrf` cookie is created when absent — `app.py:108-112`; `httponly=False`,
  `samesite="lax"`, `secure` only over HTTPS (`app.py:109-112`).
- Cookie name `rh_csrf` — `auth.py:25`. Browser client reads the cookie and sends
  `X-CSRF-Token` — `research_hub/static/app.js:28-31`.

**`CSRF_EXEMPT` membership is exactly three paths** — `app.py:43-45`:
`/api/auth/setup`, `/api/auth/login`, `/api/auth/register`.

**Consequences that tests and the frontend must respect:**

1. A POST with **no session cookie** is not CSRF-checked (predicate requires
   `has_session`) and receives **401** from the router dependency. A test that expects
   403 without logging in is wrong.
2. A POST/PUT/PATCH/DELETE with a session cookie but a missing or mismatched
   `X-CSRF-Token` receives **403** from `app.py:99-101`.
3. GET requests are outside the method set at `app.py:95` and never require CSRF.
4. `POST /api/auth/logout` with a session cookie is CSRF-checked and needs the header;
   without a session it is not checked and simply returns `{"ok": true}`.
5. The CSRF cookie is set on any response when absent (`app.py:108-112`), so a bootstrap
   `GET /api/auth/state` (or login) supplies it.

### 2.3 `GET /api/summary` — concrete contract

- Route `GET /api/summary` → `return db.summary(user["id"])` (`app.py:612-614`).
- Auth: router dependency (`app.py:116`) plus handler dependency; no CSRF (GET).
- Scoping: `db.summary(user_id)` filters papers with `WHERE user_id = ?`
  (`db.py:691-694`) and activity with `WHERE e.user_id = ?` (`db.py:709-712`).
- Response keys, exactly (`db.py:718-720`):
  `total_papers`, `by_status`, `buckets`, `has_demo`, `upcoming_deadlines`,
  `recent_activity`.
- `by_status` is a `{status: count}` map (`db.py:695-697`); `buckets` is
  `{bucket_name: summed_count}` built from `BUCKETS` (`db.py:698-699`).
- `upcoming_deadlines` rows carry `id`, `title`, `journal_name`, `revision_deadline`
  (`db.py:704-708`), limited to 8, filtered to non-empty deadlines `>= today`.
- `recent_activity` rows carry `id`, `paper_id`, `event_type`, `from_status`,
  `to_status`, `note`, `actor`, `created_at`, `title` (`db.py:713-717`), limited to 12.

### 2.4 Literature save contract — concrete models and mapping

There is **one create/save route**, `POST /api/lit/library` (`app.py:986-992`);
`PATCH` and `DELETE` are persistence routes too, but no second create route exists.
There is **no feed-specific save endpoint** (`/api/feed/save`,
`/api/feed/following/save` and similar are absent from the route inventory).

**`LitSaveIn` fields** (`app.py:216-229`) — `title` is required; all others default:

| Field | Type/default | Notes |
|---|---|---|
| `title` | `str`, required | `literature.save_item` rejects blank after strip (`literature.py:458-460`) |
| `authors` | `str = ""` | stripped at save (`literature.py:500`) |
| `year` | `Optional[int] = None` | coerced with `int()`; invalid becomes `None` (`literature.py:462-466`) |
| `venue` | `str = ""` | stripped (`literature.py:501`) |
| `doi` | `str = ""` | cleaned via `source_base.clean_doi` (`literature.py:461`) |
| `abstract` | `str = ""` | truncated to 20,000 chars (`literature.py:502-503`) |
| `url` | `str = ""` | stripped (`literature.py:503`) |
| `source` | `str = "manual"` | default `"manual"`; stored as `(source or "manual")` (`literature.py:504`) |
| `external_id` | `str = ""` | stripped (`literature.py:505`) |
| `retrieved_at` | `str = ""` | empty becomes server `_now()` (`literature.py:506`) |
| `tags` | `str = ""` | stripped (`literature.py:507`) |
| `notes` | `str = ""` | stripped (`literature.py:507`) |
| `paper_id` | `str = ""` | if set, must be a paper owned by the same user (`literature.py:447-449`, `:491`) |

**`FollowIn` fields** (`app.py:287-291`): `openalex_id` (required), `display_name`
(required), `orcid` (default `""`), `institution` (default `""`). These match the keys
of each `suggested_authors` entry (`homefeed.py:194-198`), so a suggestion can be posted
to `POST /api/feed/follows` unchanged.

**Save behaviour** (`literature.py:457-513`):

- Duplicate detection is per user: first by normalised DOI
  (`WHERE user_id = ? AND lower(doi) = lower(?)`, `:469-473`), then by same year plus
  normalised title (`:475-480`). A duplicate returns the existing row with
  `duplicate: True` (`:481-484`); a new row returns `duplicate: False` (`:511-513`).
- Library cap: `MAX_LIBRARY_ITEMS`, exceeding it raises `ValueError` → 422
  (`:485-490`; route `app.py:990-991`).
- Insert binds `user_id` and `created_by`, and reads only the named `LitSaveIn` keys
  (`:496-508`); unknown keys are not persisted.
- `update_item` accepts only `tags`, `notes`, `paper_id` (`:547-552`), checks ownership
  (`WHERE id = ? AND user_id = ?`, `:555-565`), and validates a new `paper_id` against
  the user's papers (`:551-552`). `delete_item` deletes with both id and `user_id`
  (`:571-577`).

**Mapping a feed item (the object returned in `items[]`) to `LitSaveIn`.** Observed feed
item keys are in the test fixture (`tests/test_research_hub.py:1155-1180`) and are
mutated only by `retrieved_at` (`homefeed.py:280-281`):

| `LitSaveIn` | Feed item source | Caveat |
|---|---|---|
| `title` | `item["title"]` | required |
| `authors` | `item["authors"]` | pre-joined string |
| `year` | `item["year"]` | int |
| `venue` | `item["venue"]` | |
| `doi` | `item["doi"]` | |
| `abstract` | `item.get("abstract", "")` | the adapter's `recent_works` shape was not read; the test fixture has no `abstract` key, so omit when absent |
| `url` | `item["url"]` | |
| `source` | set `"openalex"` explicitly | model default is `"manual"` (`app.py:224`); provenance must be explicit |
| `external_id` | `item.get("external_id") or item.get("oa_id", "")` | both keys appear in the fixture (`:1159`, `:1170`); the adapter was not read |
| `retrieved_at` | `item["retrieved_at"]` | added by `homefeed.py:280-281` |
| `tags` | `""` or user input | do not invent tags |
| `notes` | `""` | do not invent notes |
| `paper_id` | `""` or the user's paper id | ownership validated on save |

Feed-only keys (`type`, `publication_date`, `citations_openalex`, `open_access`,
`author_details`, `is_retracted`) have no `LitSaveIn` field and are not persisted by
`save_item`.

### 2.5 `latest` payload — exact keys

`GET /api/feed` → `homefeed.latest(user)` (`app.py:1015-1017`); refresh →
`latest(user, refresh=True)` (`app.py:1020-1022`).

Core payload (`homefeed.py:287-295`): `mode`, `queries`, `items`, `filtered_out`,
`window_days`, `retrieved_at`, `errors`.
`_present` additions (`homefeed.py:207-221`): `cached`, `stale`, `cooldown_seconds`,
`cache_hours` (6), `refresh_cooldown_minutes` (15), `followed_count`, `follow_limit`
(20), `follows`, `suggested_authors` (max 8), `source` (`"openalex"`),
`usage` (`literature.usage(user["id"])["openalex"]`), `disclaimer`.

**Full latest key set (19):**
`mode`, `queries`, `items`, `filtered_out`, `window_days`, `retrieved_at`, `errors`,
`cached`, `stale`, `cooldown_seconds`, `cache_hours`, `refresh_cooldown_minutes`,
`followed_count`, `follow_limit`, `follows`, `suggested_authors`, `source`, `usage`,
`disclaimer`.

Modes (`homefeed.py:224-268`):
- `"personalized"`: up to 2 focus phrases from real papers/library (`:116-140`), 60-day
  window (`:31`, `:229`), one provider call per query (`:246-252`).
- `"broad"`: no phrases; 14-day window; one provider call (`:226-227`, `:262-268`).
- `"broad-fallback"`: personalized queries all returned empty with no error
  (`:258-261`), then the broad call at `:262-268`. In this mode `window_days` is 14 and
  `queries` still contains the attempted phrases because `"queries": used_queries if
  mode != "broad" else []` (`:289`) — i.e. `queries` is non-empty even though the broad
  fallback supplied the items.
- `filtered_out` counts only sanity-filter drops (`homefeed.py:273-278`); dedupe drops
  (`:161-170`) and truncation to 20 (`:279`) are not counted.
- Items gain `retrieved_at` (`:280-281`).

### 2.6 `following` payload — exact keys and corrected differences

`GET /api/feed/following` (`app.py:1025-1027`); refresh
(`app.py:1030-1032`). There are **two distinct shapes**.

**Populated following** (`homefeed.py:313-349` core + `:352-367` presentation):
core keys `items`, `retrieved_at`, `window_days`, `errors` (`:345-346`);
`_following_present` adds `follows`, `cached`, `stale`, `cooldown_seconds`,
`cache_hours`, `refresh_cooldown_minutes`, `followed_count`, `follow_limit`, `source`,
`disclaimer`, `message`.

**Full populated key set (15):**
`items`, `retrieved_at`, `window_days`, `errors`, `follows`, `cached`, `stale`,
`cooldown_seconds`, `cache_hours`, `refresh_cooldown_minutes`, `followed_count`,
`follow_limit`, `source`, `disclaimer`, `message`.

**Zero-follows following** (`homefeed.py:303-312`) — 13 keys:
`items`, `follows`, `cached`, `stale`, `cooldown_seconds`, `cache_hours`,
`retrieved_at`, `errors`, `source`, `followed_count`, `disclaimer`, `follow_limit`,
`message`.

Corrected relationship: **zero-follows is the populated shape minus
`refresh_cooldown_minutes` and `window_days`.** It adds no keys the populated shape
lacks. Both variants include `message`; the zero variant sets
`"You are not following any researchers yet."`, the populated variant sets `""` when
items exist and `"No recent works found for the researchers you follow."` otherwise
(`homefeed.py:365-366`).

Corrected latest-vs-following differences:

| Property | latest | following (populated) | following (zero) |
|---|---|---|---|
| `mode`, `queries`, `filtered_out` | yes | no | no |
| `window_days` | yes | yes | **no** |
| `refresh_cooldown_minutes` | yes | yes | **no** |
| `suggested_authors`, `usage` | yes | **no** | **no** |
| `message` | no | yes | yes |
| `follows`, `followed_count`, `follow_limit` | yes | yes | yes |

The previous revision's claim that populated `following` lacks `window_days`, and its
"vice versa (`suggested_authors`, `usage`)" clause, were both wrong and are removed.

### 2.7 Cache, cooldown and quota — corrected maximum and nuances

Constants: `CACHE_HOURS = 6`, `REFRESH_COOLDOWN_MINUTES = 15`, `MAX_FOLLOWS = 20`,
`FEED_LIMIT = 20` (`homefeed.py:27-30`).

- **Key:** `"feed:" + sha256(json.dumps({"kind": kind, **payload}, sort_keys=True))[:40]`
  (`homefeed.py:59-61`). For `latest`, payload is
  `{"queries": [...], "today": "YYYY-MM-DD", "window": 60 or 14}` (`:230-231`);
  for `following`, `{"ids": [...], "today": ..., "window": 180}` (`:316-317`).
  **No `user_id` in either key.**
- **Read:** miss when no row or `expires_at <= now` (`homefeed.py:64-75`).
- **Write:** upsert into `search_cache(key, provider, payload, retrieved_at,
  expires_at)` with a 6-hour TTL (`:90-103`); written only when `clean` is non-empty
  (`:296-297`, `:347-348`).
- **GET cache hit:** `cached=True`; `cooldown_seconds` is `0` on this path
  (`:233-234`, `:319-321`).
- **Refresh within 15 minutes:** returns the cached payload with `cached=True` and the
  remaining `cooldown_seconds`; no provider call (`:235-240`, `:322-327`). A client can
  also derive elapsed time from `retrieved_at` + `refresh_cooldown_minutes`, which are
  both in the payload; reading the refresh response is still the safe path.
- **Refresh after the cooldown or with no cache:** live fetch (`:241-298`, `:329-349`).
- **Stale fallback:** only when the provider/quota raises **and** an unexpired cache row
  exists but this fetch produced no clean items; returns the previous payload with
  `stale=True` plus `errors` (`:283-285`, `:342-344`). An already-expired row is a miss
  (`:64-75`), so it cannot produce a stale fallback.
- **Errors:** provider and quota failures are HTTP 200 with `errors["openalex"]`
  (`:253-255`, `:270-271`, `:336-337`).
- **Quota ordering:** `_external` calls `literature.consume_quota(user_id, "openalex")`
  **before** `openalex.recent_works(...)` (`homefeed.py:173-176`), so a failed call is
  still charged.
- **Quota maximum — corrected:** a personalized latest request makes up to 2 query
  calls; if both return empty with no error, it enters `broad-fallback` and makes a
  **third** call (`:246-268`). Therefore the maximum is **3** OpenAlex list calls for a
  personalized `latest`, 1 for broad `latest`, and 1 for `following`. The previous
  revision's "up to 2" was wrong.
- **Documentation mismatch:** `DATA_SOURCES.md:58` states "a personalized feed uses at
  most two calls". That is inconsistent with the broad-fallback path. This report
  **flags `DATA_SOURCES.md:58` as needing an update** (for example, "up to two
  personalised calls plus one broad fallback call"); editing it is outside this task's
  allowed write path, so the mismatch is recorded rather than fixed.
- **Broad-fallback cache-key nuance:** the key is computed before the fallback from the
  personalized `queries` and 60-day `window` (`:230-231`), but the payload written at
  `:296-297` has `mode="broad-fallback"`, `window_days=14`, and the attempted `queries`
  list. The cached key therefore does not describe the cached payload's window. It is
  not a privacy leak, but tests must not assume key fields equal payload fields.

### 2.8 Follows API (private, per-user)

- `GET /api/feed/follows` → `{"follows": homefeed.list_follows(user["id"]), "limit": 20}`
  (`app.py:1035-1038`); list SQL is `WHERE user_id = ? ORDER BY created_at DESC`
  (`homefeed.py:390-392`).
- `POST /api/feed/follows` (`app.py:1041-1047`) → `homefeed.follow`; OpenAlex id
  normalised to `https://openalex.org/A…` (`homefeed.py:44`, `:372-376`); display name
  required (`:400-403`); duplicate returns the existing row with `duplicate: True`
  (`:404-407`); 21st follow raises `ValueError` → 422 (`:408-410`).
- `DELETE /api/feed/follows/{follow_id}` deletes with `WHERE id = ? AND user_id = ?`
  (`homefeed.py:427-434`); falsey → 404 (`app.py:1052-1053`).
- Inserts bind `user["id"]` (`homefeed.py:417-419`).

### 2.9 Findings relevant to Phase 1 integration

1. **Payload shapes are not interchangeable.** Use separate types for latest, populated
   following and zero-follows following (exact keys in §2.5/§2.6). In particular,
   `window_days` exists on populated following, and neither following variant has
   `suggested_authors` or `usage`.
2. **Auth vs CSRF status codes differ.** No session → **401** from `app.py:60-65`; a
   session with a missing/mismatched token → **403 JSONResponse** from `app.py:99-101`.
   Tests and UI error handling must distinguish them.
3. **Quota maximum is 3 for personalized latest** because of the broad fallback; the
   `DATA_SOURCES.md:58` copy saying "at most two" should be corrected by the docs owner.
4. **Broad-fallback cache row is stored under the pre-fallback key** with a different
   `window_days` (`homefeed.py:230-231` vs `:296-297`) — internal nuance only.
5. **Privacy boundary has two parts.** (a) The two-word focus phrases are transmitted to
   OpenAlex as `search` (`homefeed.py:248-252`); this egress is documented and accepted
   in `DATA_SOURCES.md:70-73` and `ARCHITECTURE.md:189-190`, and was flagged more broadly
   in T-102 §I.3. (b) The same phrases are stored plaintext in the shared `search_cache`
   `payload` under a key without `user_id` (`homefeed.py:59-61`, `:287-297`). Both are
   observations for the security/product owner; no storage change is proposed.
6. **Empty-successful-refresh state:** with a good cache row present, a successful but
   empty provider response returns `items=[]`, `cached=False`, `stale=False`, and does
   not overwrite the cache (`homefeed.py:283-297`). The frontend needs a designed empty
   state distinct from stale and error.
7. **No feed save endpoint exists and none is invented.** Saving a feed item uses
   `POST /api/lit/library` with `LitSaveIn` (§2.4); following uses
   `POST /api/feed/follows` with `FollowIn`.

### 2.10 Test plan — exists / extend / new delta against current tests

The list below is a delta against the tests that already exist. **Do not re-add the
existing coverage.** All new tests should use the temp-DB fixtures
(`tests/test_research_hub.py:33-52`, `tests/test_phase7.py:23-41`) and the existing
`_mock_feed` helper (`tests/test_research_hub.py:1183-1193`); no network.

#### Existing coverage (do not duplicate)

| Existing test | Evidence | Covers |
|---|---|---|
| `test_feed_validation_drops_future_retracted_and_non_articles` | `test_research_hub.py:1196-1211` | sanity filter + DOI/title dedupe |
| `test_feed_never_personalizes_from_demo_papers` | `:1214-1224` | demo rows excluded; broad mode |
| `test_feed_personalizes_from_real_papers_and_filters_bad_records` | `:1226-1252` | personalization, `filtered_out`, suggestions, followed-author exclusion |
| `test_feed_cache_refresh_cooldown_and_quota` | `:1255-1272` | warm cache, cooldown, forced refresh, usage counts |
| `test_feed_provider_failure_is_honest_and_labels_stale_cache` | `:1275-1299` | stale labelling; deleted-cache failure |
| `test_private_follows_crud_dedupe_limit_and_scoping` | `:1302-1334` | follow CRUD, normalisation, duplicate, blank name, limit, delete 404, direct `homefeed.unfollow("someone-else", …)` |
| `test_following_feed_queries_only_followed_author_ids` | `:1337-1351` | zero-follows message, `author_ids` query, cache hit |
| `test_feed_endpoints_require_authentication` | `:1354-1362` | 401 on `GET /api/feed`, `GET /api/feed/following`, `POST /api/feed/refresh`, `GET /api/feed/follows` |
| `test_library_save_dedupes_and_updates` | `:1014-1030` | save, duplicate `True`, list, PATCH, query, delete |
| Summary tests | `:209-217`, `:234-246`, `:249-252` | totals/buckets/activity, `has_demo`, deadlines |
| `test_api_requires_authentication` | `:109-117` | generic 401 (papers/documents/demo) |
| `test_login_logout_flow` | `:120-130` | login, `/auth/me`, logout, post-logout 401 |
| `test_papers_and_documents_are_isolated_between_accounts` | `test_phase7.py:77-91` | cross-account papers/documents |
| `test_library_and_comparison_data_are_scoped` | `test_phase7.py:94-106` | cross-account library **list** + comparison |
| `test_csrf_is_required_for_state_changes` | `test_phase7.py:198-204` | generic 403 on `/api/papers` missing/wrong token |
| `test_csrf_exempts_first_run_and_login` | `test_phase7.py:207-212` | setup/login exempt |

#### Delta to implement (status: EXTEND = add assertions to an existing test; NEW = new test)

| ID | Status | Test to add | Why / expected assertion |
|---|---|---|---|
| D1 | NEW | Method matrix | `GET /api/feed/refresh` → 405; `POST /api/feed` → 405; same for `GET /api/feed/following/refresh` / `POST /api/feed/following`; routes are method-specific (`app.py:1015-1032`) |
| D2 | NEW | Exact latest key set | assert the 19 keys in §2.5, including `usage`, `suggested_authors`, `mode`, `queries`; assert `"message" not in body` |
| D3 | NEW | Exact populated-following key set | assert the 15 keys in §2.6, including `window_days`; assert no `suggested_authors`, `usage`, `mode`, `queries`, `filtered_out` |
| D4 | EXTEND | Zero-follows key set | existing `:1337-1351` checks only `items`/`message`; add the 13-key snapshot and assert `window_days` and `refresh_cooldown_minutes` are **absent** |
| D5 | EXTEND | Summary key snapshot | existing tests assert individual values; add exact top-level keys from `db.py:718-720` and nested row keys from `db.py:704-717` |
| D6 | NEW | Summary cross-user isolation | second account sees its own `total_papers`/`buckets`/`recent_activity`, never the first user's; `db.py:691-694`, `:709-712` |
| D7 | EXTEND | Auth matrix | existing `:1354-1362` covers four feed routes; add `POST /api/feed/follows`, `DELETE /api/feed/follows/{id}`, `GET /api/summary`, `POST /api/lit/library`, `GET /api/lit/library`; all **401** with no session (`app.py:60-65`) |
| D8 | NEW | No-session POST is 401, not 403 | POST `/api/feed/refresh` with no session and no token → 401; proves the CSRF predicate requires a session (`app.py:95`) |
| D9 | NEW | Per-route CSRF for feed writes | with a session cookie present but no/mismatched `X-CSRF-Token`: `POST /api/feed/refresh`, `POST /api/feed/following/refresh`, `POST /api/feed/follows`, `DELETE /api/feed/follows/{id}` each → **403** `JSONResponse` with the detail from `app.py:100`; matching token → success |
| D10 | NEW | GET is outside the CSRF gate | `GET /api/feed` (and `/api/summary`) with a session and no `X-CSRF-Token` → 200 (`app.py:95`) |
| D11 | NEW | Logout CSRF when a session exists | `POST /api/auth/logout` with a session and no token → 403; with token → 200 (`app.py:414-418`, `:95-101`); complements the existing logout flow `:120-130` |
| D12 | NEW | Cross-user follows at API level | user B's `GET /api/feed/follows` does not show A's follow; `DELETE /api/feed/follows/{A_id}` as B → 404 (`homefeed.py:390-392`, `:427-434`); existing `:1325` only calls the domain function directly |
| D13 | NEW | Shared cache, per-user presentation | with one shared cache row, A and B get the same items but different `follows`, `followed_count`, `suggested_authors`, `usage` (`homefeed.py:179-221`) |
| D14 | NEW | A's papers do not steer B | A has real papers (personalized), B has none (`broad`, empty `queries`); the demo test `:1214-1224` does not cover this (`homefeed.py:116-140`, `:226-231`) |
| D15 | NEW | Expired cache + provider failure | insert an expired `search_cache` row, force `SourceError` → `stale=False`, `items=[]`, `errors["openalex"]`; existing `:1290-1296` deletes the row, which is a different case (`homefeed.py:64-75`, `:283-285`) |
| D16 | NEW | Feed quota exceeded | force `literature.QuotaExceeded` → HTTP 200, `errors["openalex"]`, no exception (`homefeed.py:253-255`, `:270-271`, `:336-337`); existing quota test is for Discover (`:1007-1011`) |
| D17 | NEW | Day rollover | monkeypatch `homefeed._today`; a new date changes the cache key and fetches even when an old unexpired row exists (`homefeed.py:230-231`, `:316-317`) |
| D18 | NEW | Successful empty refresh over a good cache | seed a valid cache row, backdate `retrieved_at` past the cooldown, provider returns `[]` → `items=[]`, `cached=False`, `stale=False`, and the old cache row is unchanged (`homefeed.py:283-297`) |
| D19 | NEW | Broad-fallback third call and payload | two personalized queries both return `[]` → exactly 3 provider calls, `mode="broad-fallback"`, `window_days=14`, attempted `queries` present; assert the `DATA_SOURCES.md:58` mismatch is documented (`homefeed.py:246-268`, `:289`) |
| D20 | EXTEND | Feed item → `LitSaveIn` mapping | extend `:1014-1030`: POST a mapped payload from a feed item (`title/authors/year/venue/doi/url/source/external_id/retrieved_at`), assert stored values and that feed-only keys are ignored; second POST → `duplicate: True` (`app.py:216-229`, `literature.py:457-513`) |
| D21 | NEW | Cross-user save mutations | B's `PATCH`/`DELETE` on A's library item → 404; extend the list-only isolation in `test_phase7.py:94-106` (`literature.py:547-577`) |

Preconditions and pitfalls for these tests:

- Use `_mock_feed` (`tests/test_research_hub.py:1183-1193`) for provider returns; it
  patches `openalex.recent_works`, after which quota is still consumed because
  `homefeed._external` charges first (`homefeed.py:173-176`). For quota assertions that
  must avoid real quota side effects, patch `homefeed._external` instead.
- CSRF assertions must log in first (cookie exists) to reach the 403 branch; an
  unauthenticated POST is 401 (§2.2).
- Never point tests at `data/*.db`; the fixtures already redirect `db.DB_PATH` and
  `storage.DOCS_DIR` to `tmp_path` (`test_research_hub.py:33-38`).
- For the exact-key tests use `set(body)` comparisons, not membership-only, so a later
  refactor cannot silently unify the latest/following shapes.

## 3. Files inspected

- `.handoff/tasks/T-106.json` — full contract.
- `.handoff/agents/product-architect/T-106-review.md` — full independent review
  (five blocking findings).
- `AGENTS.md` — instruction context (constraints, handoff format).
- `research_hub/app.py` — `1-130` (imports, `current_user`, CSRF middleware, router),
  `200-309` (`LitSaveIn`, `FollowIn` and neighbouring models), `330-439` (public auth
  routes), `600-1069` (summary, documents/sources, literature library, feed routes).
- `research_hub/homefeed.py` — full `1-436` (constants, cache, focus queries, sanity,
  `latest`, `following`, presentation, follows).
- `research_hub/db.py` — `670-739` (`summary` implementation and payload keys).
- `research_hub/auth.py` — `440-529` (CSRF helpers, session creation/lookup/revocation).
- `research_hub/literature.py` — `440-599` (save/list/get/update/delete scoping and
  duplicate handling).
- `research_hub/static/app.js` — CSRF header convention (`28-31`).
- `tests/test_research_hub.py` — `1-264` (fixtures, auth, summary tests) and
  `1000-1379` (library save, feed/follows tests); grep for `/api/summary` and
  `summary(`.
- `tests/test_phase7.py` — `1-259` (fixtures, cross-account isolation, CSRF).
- `DATA_SOURCES.md` — `40-89` (feed policy, quota wording at `:58`, transmission
  boundary at `:70-73`). Note: the actual path is the repo root `DATA_SOURCES.md`;
  `docs/DATA_SOURCES.md` does not exist.
- `ARCHITECTURE.md` — `180-224` (local-processing boundary `:189-190`, feed/cache/
  quota invariants `:192-202`).

Not inspected: `research_hub/sources/openalex.py` (provider item shape), the full
`research_hub/db.py` DDL/migrations (`search_cache` columns are taken from the SQL in
`homefeed.py:64-75`, `:90-103`), the full test suite beyond the two files above, and the
full design brief.

## 4. Files changed

- `.handoff/agents/backend-engineer/T-106.md` — this report (revision 2), the only file
  written.

**No code was changed. No tests were changed. No schema, migration, config, `.env` or
data file was read or modified.**

## 5. Decisions made

1. **Read-only audit.** Nothing in `research_hub/`, `tests/` or `data/` was written; the
   task forbids implementation and test edits.
2. **All five blocking review corrections applied:** test plan is now an exists/extend/new
   delta; auth/CSRF facts are corrected and completed; latest/following exact key sets
   are fixed; quota maximum is 3 with the `DATA_SOURCES.md:58` mismatch flagged; summary
   and save contracts are concrete from `db.py` and the actual Pydantic models.
3. **No invented endpoints or fields.** Only observed routes are listed; the save path is
   `POST /api/lit/library`; `LitSaveIn`/`FollowIn` fields are quoted from `app.py`;
   summary keys from `db.py`. The feed→save mapping uses only `LitSaveIn` fields, and
   marks the `abstract`/`external_id` adapter shape as unverified rather than invented.
4. **Test plan is a delta, not a clean-room list.** Existing coverage is listed once and
   excluded from the delta; every delta row is marked EXTEND or NEW.
5. **Documentation mismatch is flagged, not edited.** `DATA_SOURCES.md:58` says "at most
   two calls"; code can make three. Editing docs is outside the allowed write path for
   T-106, so the report recommends the owner update it.
6. **Privacy finding expanded with the egress boundary.** The outbound two-word phrases
   to OpenAlex (`homefeed.py:248-252`) are now stated alongside the at-rest cache
   observation, referencing `DATA_SOURCES.md:70-73`, `ARCHITECTURE.md:189-190` and
   T-102 §I.3. No storage change is proposed.
7. **No test command run.** No shell was available or claimed; §6/§7 state this
   explicitly.
8. **Restricted paths untouched.** No `.env*`, `data/documents/**` or database file was
   read.

## 6. Tests executed

**None.** No shell, pytest, TestClient, browser or live app was used in this revision.
No test file was edited. The delta in §2.10 is a plan, not an execution record.

## 7. Actual test results

**No test results.** There is no pass/fail evidence to report. Every behavioural claim
above is a source reading with file:line citations, not a runtime observation.

## 8. Limitations

1. **Static audit only.** No runtime exercise of `/api/feed`, `/api/feed/following`,
   refresh cooldown, cache expiry, quota exhaustion, CSRF, logout or the browser.
2. **Provider internals unread.** `research_hub/sources/openalex.py` was not inspected;
   the exact item shape from `recent_works` (notably whether it includes `abstract`) is
   assessed only from the normalized test fixture (`tests/test_research_hub.py:1155-1180`)
   and `homefeed.py`. The feed→`LitSaveIn` `abstract`/`external_id` mapping is therefore
   best-effort and must be confirmed before frontend use.
3. **Database DDL unread.** `search_cache` and `literature_items` column names are taken
   from the INSERT/SELECT SQL (`homefeed.py:64-75`, `:90-103`;
   `literature.py:496-508`), not from `db.py` migrations. No live DB was opened.
4. **Test coverage is sampled.** Only `tests/test_research_hub.py` and
   `tests/test_phase7.py` were read for this task; other test files may add coverage.
   The delta table reflects those two files.
5. **`DATA_SOURCES.md:58` remains inconsistent with the code** until the docs owner
   updates it; this report cannot edit it.
6. **Response bodies are not fully enumerated.** `POST /api/lit/library` returns the
   stored row dict plus `duplicate` (`literature.py:511-513`); the exact set of row keys
   depends on the table DDL, which was not read. Only `LitSaveIn` fields and the
   `duplicate` flag are guaranteed by this audit.
7. **Line numbers are as read on 2026-12-10**, with no pinned commit hash; a subsequent
   code change would shift them.
8. **No validator run.** `scripts/agent_handoff.py` was not executed (no shell); this
   report's headings follow the required ten-section format but are not certified by the
   validator.

## 9. Dependencies

- **Orchestrator:** re-review of the five corrected sections and the status decision;
  runs `scripts/agent_handoff.py` validation.
- **Documentation owner / orchestrator:** update `DATA_SOURCES.md:58` ("at most two
  calls" → up to two personalized calls plus one broad fallback), and keep
  `ARCHITECTURE.md:192-202` consistent; no code change required by this audit.
- **Privacy owner (T-102 §I.3):** acknowledgement of the outbound two-word phrases and
  the shared-cache storage observation; no new decision is made here.
- **Frontend Phase 1:** depends on the corrected latest/following key sets (§2.5/§2.6),
  the 401-vs-403 distinction and `X-CSRF-Token` on every write including logout (§2.2),
  and the feed→`LitSaveIn` mapping (§2.4). It must not treat latest and following as one
  type and must not expect `usage`/`suggested_authors` on following.
- **No schema migration, new provider, package or infrastructure dependency** is implied
  or proposed.

## 10. Recommended next action

1. Orchestrator: short independent re-review of the corrected sections (auth/CSRF,
   latest/following key sets, quota maximum, summary/save contracts, §2.10 delta), then
   the acceptance decision.
2. Backend engineer (new task): implement the §2.10 delta as temp-DB, network-free tests,
   starting with D2/D3/D4 (exact key sets), D8/D9/D10 (auth vs CSRF), D12-D14
   (cross-user isolation), then D15-D19 (error/stale/quota/cache states). Do not re-add
   the existing coverage.
3. Documentation owner: correct `DATA_SOURCES.md:58` for the broad-fallback third call;
   update `CHANGELOG.md`/`PROJECT_STATUS.md` if the doc change ships.
4. Frontend Phase 1: code against the exact payload sets and the 401/403/CSRF rules in
   this report; send `X-CSRF-Token` on refresh, follow/unfollow, save and logout.
5. No code, test, schema or config change is part of T-106; the report remains the only
   deliverable.
