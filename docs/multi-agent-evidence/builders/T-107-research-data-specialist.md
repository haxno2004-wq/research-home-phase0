# T-107 — Research Home feed: metadata & provenance audit

Read-only audit. No code, design or configuration was edited. No network call was made.
Audit date: 2026-12-09 (repo local). Contract: `.handoff/tasks/T-107.json`.

**Evidence legend**

- **Verified** = read directly in the cited file at the cited lines.
- **Test-name only** = the test function exists at the cited line, but its body/assertions
  were not read; its coverage strength is therefore unverified.
- **Unchecked** = the claim lives in a file or layer outside this audit's inspected set.
- **Not run** = no live/provider request was executed.

## 1. Task ID

T-107 — Research data provenance audit for the feed. Assigned agent:
`research-data-specialist`. Priority P1. Deliverable:
`.handoff/agents/research-data-specialist/T-107.md`.

## 2. Work completed

The audit inspected the feed orchestration (`research_hub/homefeed.py`), the two provider
adapters it reuses (`openalex.py`, `crossref.py`), shared HTTP/DOI plumbing
(`sources/base.py`), the ORCID importer (`research_hub/orcid.py`), the provider registry
(`DATA_SOURCES.md`), and the feed-related test names in `tests/test_research_hub.py`.
The findings below are grouped by acceptance criterion, then prioritised.

### A. Identifier normalization and validation (criterion 1)

| Identifier | Normalisation in inspected code | Validation before use | Evidence |
|---|---|---|---|
| DOI (verification/search path) | Trim; strip `https://doi.org/`, `http://doi.org/`, `doi:`, `DOI:` case-insensitively; trim again. No lowercasing, no suffix rewrite. | **None.** Any non-empty remainder is accepted; there is no `10.\d{4,9}/…` shape check and no check digit. | `research_hub/sources/base.py:50-55`; pre-network use at `openalex.py:39-49` and `crossref.py:15-24` |
| DOI (feed display) | OpenAlex adapter strips only the exact `https://doi.org/` prefix. | None beyond the above; Crossref returns `DOI` verbatim. | `openalex.py:64`, `openalex.py:249-250`, `crossref.py:34` |
| DOI (feed dedupe key) | `strip().lower()` only. It does **not** call `clean_doi`, so a `doi:`/`http://doi.org/` variant would key differently from the bare DOI. | None. A non-DOI string can become a dedupe key. | `homefeed.py:164-165` |
| ORCID (import) | Removes `ORCID:`/URL prefix, spaces and hyphens; uppercases; canonical hyphenated form. | Yes: 16 chars, `\d{15}[\dX]`, ISO 7064 MOD 11-2 checksum; rejected before the HTTP call. | `research_hub/orcid.py:72-94`, `orcid.py:231-234` |
| ORCID (feed author chip / follow row) | Strips three prefixes; truncates to 40 characters. No canonical hyphenation or checksum. | None. | `homefeed.py:379-384`, stored at `homefeed.py:415-419` |
| OpenAlex author ID | Optional `https?://openalex.org/` prefix + `A\d+`, canonicalised to `https://openalex.org/` + uppercase ID. | Shape regex only; no provider existence check. | `homefeed.py:44`, `homefeed.py:372-376` |
| ISSN | Passed through (`issn_l`; first two Crossref ISSNs joined). | None in inspected code (no ISSN check digit). | `openalex.py:69`, `openalex.py:163`, `crossref.py:41` |

Verified facts:

1. **DOI syntax is not validated before a provider request.** `fetch_work_by_doi` treats
   any non-empty `clean_doi` result as usable and interpolates it into the request path
   (`openalex.py:41-44`; `crossref.py:17-20`). This diverges from the skill rule
   "validate syntax before a network call"; a malformed identifier would be transmitted
   as a URL path segment and the caller would see a provider error rather than an
   upfront rejection.
2. **The feed's dedupe normaliser is not the shared DOI normaliser.** `_dedupe` uses
   `strip().lower()` only (`homefeed.py:164`), while `base.clean_doi` exists and is used
   elsewhere. For current OpenAlex feed records this is masked because `_normalize_work`
   strips the standard `https://doi.org/` prefix (`openalex.py:64`). It remains a latent
   defect for any future provider or record that returns `http://doi.org/…`, `doi:…`,
   uppercase scheme, or a URL-encoded DOI. **Verified code path; actual provider payload
   shapes were not observed (no live check).**
3. **ORCID normalisation is inconsistent across the product.** The importer has a strong,
   checksum-enforcing implementation (`orcid.py:72-94`), but the feed's self-exclusion
   and follow storage use a permissive truncating cleaner (`homefeed.py:379-384`).
   A follow row can therefore store an invalid or non-canonical ORCID that would fail
   `orcid.normalize_orcid`. The practical impact is limited (the field is display/self-
   exclusion only), but it contradicts the "normalized and checksum-validated" claim in
   `DATA_SOURCES.md:80-83` if that claim is read as covering every ORCID field.
4. **OpenAlex author IDs from the provider are not re-canonicalised** at the adapter
   boundary: `author_details` returns `auth.get("id")` verbatim
   (`openalex.py:230`). Follow/self-exclusion comparisons rely on the provider emitting
   the canonical uppercase form (`homefeed.py:182`, `homefeed.py:189`). This is an
   unchecked assumption about the provider, not a verified provider guarantee.

### B. Provider, retrieval time and cache attribution (criterion 2)

**Preserved (verified):**

- The response names the provider: `"source": "openalex"` (`homefeed.py:218`,
  `homefeed.py:363`) and a plain-language disclaimer at `homefeed.py:38-42,220`.
- Retrieval time is stored at payload level (`retrieved_at` at `homefeed.py:293,345`)
  and per item (`homefeed.py:280-281`, `homefeed.py:340-341`). Both use UTC ISO-8601
  seconds (`_now`, `homefeed.py:47-48`).
- Cache provenance is stored in SQLite `search_cache`: `provider`, `payload`,
  `retrieved_at`, `expires_at` (`homefeed.py:67-69,96-101`). The feed uses the literal
  provider key `openalex_feed` (`homefeed.py:101`), matching `DATA_SOURCES.md:60-61`.
- The cache key is a SHA-256 of `kind` plus sorted query payload (queries, date, window),
  truncated to 40 hex chars (`homefeed.py:59-61`). It is deterministic and does not
  include user identity.
- TTL is six hours (`homefeed.py:27`, expiry write at `homefeed.py:90-92`) and expired
  rows are not served (`homefeed.py:70`).
- Cache status is explicit: `cached` (`homefeed.py:209,234,239`), `stale`
  (`homefeed.py:210,285,344`), `cooldown_seconds` (`homefeed.py:211`), `cache_hours`
  (`homefeed.py:212`), `refresh_cooldown_minutes` (`homefeed.py:213`).
- A refresh inside the 15-minute cooldown returns the cached payload and the remaining
  cooldown instead of calling the provider (`homefeed.py:235-240`; following:
  `homefeed.py:322-327`). Verified honest throttling.
- On a provider failure with a previous cache entry and no clean items, the stale cached
  payload is returned with `stale=True` and the error (`homefeed.py:283-285,342-344`).
  The `retrieved_at` shown is the original retrieval time, not a fabricated "now".
- Provider errors are distinguished from empty results: `errors` dict
  (`homefeed.py:254,271,294`), `SourceError` messages (`base.py:38-47`), and HTTP 404
  mapped to `None` only when `not_found_ok=True` (`base.py:38-40`). That is a genuine
  "unknown/not indexed" path separate from "provider failed".

**Lost or weakened (verified):**

- No field-level provenance. The payload has one provider-level `source`; individual
  fields do not carry provider, retrieval time or verification state. For a single-
  provider feed this is a reasonable simplification but does not satisfy the strict
  reading of `DATA_SOURCES.md:122` ("every displayed metric carries: source name,
  retrieval date, verification status").
- There is no explicit verification/status flag for feed items. The disclaimer says
  author identity is "not independently verified" (`homefeed.py:42`), but the payload
  does not expose `verified: false` / `verification: "provider-only"` per item. Consumers
  must infer it from prose.
- `filtered_out` is an aggregate count of `_sane` failures only (`homefeed.py:273-279`);
  records dropped by dedupe are **not** counted, and the reason (future date, bad type,
  retracted, blank title) is not itemised.
- Deduped duplicates are discarded with no record of which record was kept, what the
  conflicting identifier was, or that an ambiguity existed (`homefeed.py:161-170`).
- Absent values are flattened to empty strings in `_normalize_work`
  (`openalex.py:63-75`: `or ""` for title/venue/ISSN/OA URL). Empty and "provider did not
  supply" are indistinguishable in the item. `cited_by_count` alone can stay `None`.
- Provider date retrieval time is per item, but it is the time this process assembled the
  response, overwritten on every live build (`homefeed.py:280-281`); it is not the
  provider's record-update time. That is acceptable if labelled as retrieval time, which
  the field name implies.
- Minor: `_cache_get_any` is defined (`homefeed.py:78-87`) but not called anywhere in
  `homefeed.py`; whether another module uses this private helper is unchecked.
- Minor: cache provider key (`openalex_feed`) and response source (`openalex`) differ.
  This is documented (`DATA_SOURCES.md:60-61`) and not misleading, but consumers joining
  the two strings must know the mapping.

### C. Demo-data labelling (criterion 3, first half)

- **The feed synthesises no demo/sample rows.** A full read of `homefeed.py` found no
  hard-coded sample items; every item comes from `openalex.recent_works`
  (`homefeed.py:173-176,264-269`). Demo data is therefore not silently presented as real
  feed data by this module.
- Demo papers are excluded from personalisation: `if paper.get("is_demo"): continue`
  (`homefeed.py:125-128`), with an explicit comment that demo records must never steer a
  real feed. Verified.
- ORCID import excludes demo papers from matching and from the existing-paper index
  (`orcid.py:320,328-331`), so an import cannot overwrite or link a demo row. Verified.
- Test names exist for these behaviours — `test_demo_data_is_flagged_and_isolated`
  (`tests/test_research_hub.py:234`) and
  `test_feed_never_personalizes_from_demo_papers` (`tests/test_research_hub.py:1214`) —
  **test-name only**; their assertions were not read.
- **Residual risk, unchecked:** if the UI renders demo rows from another endpoint
  alongside the feed, or if a stored `is_demo` value is lost in serialisation, this audit
  cannot see it. The UI/templates were not inspected.

### D. Unknown / unavailable handling (criterion 3, second half)

- **Invalid or implausible provider records are dropped, not invented.** `_sane` requires
  a non-empty title, rejects retracted records, non-`article|review` types, future dates,
  pre-1900 dates, invalid ISO dates, and years outside 1900–today
  (`homefeed.py:143-158`). Dropped records increment `filtered_out`
  (`homefeed.py:273-279`).
- A record with no `publication_date` but a valid integer `year` is accepted
  (`homefeed.py:157-158`); a record with a missing DOI is accepted and deduped by title
  (`homefeed.py:164-165`). These are reasonable "partial metadata" paths, but the
  resulting item still shows an empty/absent field rather than an explicit "unknown".
- **Provider failure is not reported as an empty success.** Failures populate `errors`
  and (when clean items exist) partial results are shown with the error; when nothing is
  usable and a stale cache exists, the stale payload is labelled. When there is no cache,
  `latest()` returns an empty `items` list plus `errors` but **no `message` field** for
  the latest feed (`homefeed.py:287-298`); `following()` does provide a message
  (`homefeed.py:365-366`). Whether the UI renders `errors` honestly is **unchecked**.
- The disclaimer explicitly states that "latest" means recently published or indexed,
  that coverage varies, that the feed is not complete or real-time, and that author
  identity is not independently verified (`homefeed.py:38-42`). Verified text.
- ORCID import never fills missing authors: blank authors plus an explicit
  "not provided, never inferred" note (`orcid.py:350-355`), and failed fetches are
  recorded as failed import rows before re-raising (`orcid.py:309-314`). Verified.
- One honest-labelling gap: because `_normalize_work` coerces absent strings to `""`
  (`openalex.py:63-75`), a UI cannot distinguish "provider reported no venue" from
  "venue field absent". This is a data-model limitation, not fabricated data.

### E. Deduplication (criterion 3, third part)

- **Feed dedupe key:** `d:<doi lowercased>` when a DOI exists, otherwise
  `t:<normalised title>`, where normalisation lowercases and replaces non-alphanumerics
  with spaces (`homefeed.py:55-56,161-170`). The first occurrence wins; later duplicates
  are skipped.
- **Known weakness:** title-only matching has no year or author component, so two
  genuinely different works sharing a title would merge. Conversely, the same work with
  differently formatted DOIs would not merge. No ambiguity/conflict is recorded (the
  skill's "never merge on title alone without recording the ambiguity" is not met).
  Single-provider OpenAlex data makes the practical rate low, but the code path is
  verified.
- **Dedupe does not count or report dropped duplicates**, so `filtered_out` is not a
  fidelity signal for duplicate volume (`homefeed.py:273-279` counts only `_sane`
  failures).
- **ORCID dedupe is materially stronger:** stable key priority put-code → lowercased DOI
  → normalised title|year (`orcid.py:176-178,192-198`); identity keys are accumulated so
  any match suppresses a duplicate (`orcid.py:210-222`); existing-paper matching refuses
  to guess when multiple candidates exist and skips ambiguous links with an explicit user
  message (`orcid.py:256-277,381-388`). Verified.
- **Follow dedupe** is by canonical OpenAlex ID with a duplicate flag
  (`homefeed.py:404-407`). The check-then-insert is not atomic; a DB uniqueness
  constraint was not inspected (schema excluded/unread), so concurrent duplicate
  insertion is **unchecked**.

### F. Private-data boundaries (criterion 4)

- **What leaves the machine in the inspected feed path:** OpenAlex query parameters only —
  free-text search phrases, `from_publication_date`/`to_publication_date`, type filters,
  retraction filter, up to 20 followed OpenAlex author IDs, and a `mailto` contact
  (`openalex.py:265-286`; `base.py:17-19,27-36`). No manuscript, uploaded file, full
  text, abstract body, user name, email or password is placed in these parameters by the
  inspected code.
- **Material privacy finding (verified code, disclosure gap):** personalisation phrases
  are derived not only from public paper metadata but also from **private library notes**:
  `homefeed._focus_queries` joins `title`, `tags` and `notes`
  (`homefeed.py:133-136`) and reduces the text to one bigram per item
  (`textproc.bigrams(text, limit=1)`), up to two phrases (`homefeed.py:34`), each capped
  at 120 characters (`homefeed.py:36`). Those phrases are then sent as
  `title_and_abstract.search` to OpenAlex (`homefeed.py:245-252`; `openalex.py:276-278`).
  The provider registry says lookups send "a user-typed search phrase"
  (`DATA_SOURCES.md:5-6`) and discloses that saved library sources are "reduced locally
  to at most two two-word phrases" (`DATA_SOURCES.md:70-73`), but it does not state that
  free-text **notes** can be the source of those phrases. This is a user-content egress
  path that needs an explicit UI disclosure and/or exclusion. I did **not** verify how the
  UI describes it (UI uninspected).
- `journals.build_queries(paper)` is called on the user's real papers
  (`homefeed.py:125-132`) but `research_hub/journals.py` was outside the read budget, so
  whether it also uses notes/abstracts is **unchecked**.
- Followed authors are represented only by public OpenAlex author IDs when the Following
  feed is queried (`homefeed.py:313,330-334`; `openalex.py:273-275`). The signed-in
  user's own ORCID is used **locally only**, to exclude the user from suggested authors
  (`homefeed.py:184,191`); it is not sent in feed queries.
- ORCID import sends only the canonical ORCID iD (`orcid.py:225-234`) and is described as
  consent-gated; the docstring places consent enforcement on the caller
  (`orcid.py:297-306`). The route/UI that must enforce consent was not inspected, so
  consent enforcement is **unchecked**.
- Paid-mode helpers exist to block ORCID calls in a commercial instance
  (`orcid.py:51-69`), but `import_works` does not itself call `import_enabled()`.
  Whether the caller checks it is **unchecked** — a potential licence-boundary gap, not a
  confirmed defect.
- Per-user scoping is expressed by passing `user["id"]` into every DB/quota call
  (`homefeed.py:125,133,175,181,219,303,387-394`), but the SQL predicates live in
  `db.py`, which was not inspected. Server-side scoping is therefore **code-intent
  verified, enforcement unchecked**.
- Local persistence: the `search_cache` payload stores the derived queries and feed items
  locally (`homefeed.py:287-297`), including phrases that may derive from notes. This is
  local-only; the external exposure is the query call itself, not the cache.

### G. Test coverage map (test names only)

The following feed/provenance-relevant test names exist (bodies and assertions unread):

- `test_clean_doi_strips_known_prefixes` — `tests/test_research_hub.py:420`
- `test_literature_search_merges_and_caches` — `:978`
- `test_literature_search_reports_provider_failure_and_quota` — `:997`
- `test_library_save_dedupes_and_updates` — `:1014`
- `test_feed_validation_drops_future_retracted_and_non_articles` — `:1196`
- `test_feed_never_personalizes_from_demo_papers` — `:1214`
- `test_feed_personalizes_from_real_papers_and_filters_bad_records` — `:1226`
- `test_feed_cache_refresh_cooldown_and_quota` — `:1255`
- `test_feed_provider_failure_is_honest_and_labels_stale_cache` — `:1275`
- `test_private_follows_crud_dedupe_limit_and_scoping` — `:1302`
- `test_following_feed_queries_only_followed_author_ids` — `:1337`
- `test_feed_endpoints_require_authentication` — `:1354`

Observation, stated carefully: the grep pattern used to find these names had no match for
malformed-DOI syntax, DOI-variant dedupe, notes-derived-query exclusion, or ORCID checksum
in the feed/follow path. Absence of a matching **name** is weak evidence, not proof that
no such test or assertion exists elsewhere.

### H. Prioritised findings

1. **P1 — Private notes can egress to OpenAlex as search phrases.** Verified at
   `homefeed.py:133-136` → `homefeed.py:248-252` → `openalex.py:276-278`. The registry
   does not clearly disclose notes as a source (`DATA_SOURCES.md:5-6,70-73`). Recommend an
   owner decision: exclude `notes` from `_focus_queries`, or require explicit opt-in, and
   state the derivation in the UI. (No code change made by this audit.)
2. **P2 — DOI syntax is not validated before provider calls.** `base.py:50-55` only
   strips wrappers; `openalex.py:41-44` and `crossref.py:17-20` transmit any non-empty
   result. Recommend a small `10.\d{4,9}/\S+` shape gate in `clean_doi` (or a separate
   validator) and a regression test.
3. **P2 — Feed dedupe uses a second, weaker DOI normaliser.** `homefeed.py:164` does not
   call `clean_doi`, so prefixed/URL DOI variants would not collapse. Recommend reusing
   `clean_doi` (plus lowercase) for the dedupe key, and adding year to the title fallback.
4. **P2 — ORCID handling is inconsistent.** Import enforces ISO 7064 (`orcid.py:72-94`);
   feed/follow cleaning truncates at 40 with no checksum (`homefeed.py:379-384,415-419`).
   Recommend routing all ORCID values through `orcid.normalize_orcid` and rejecting
   invalid values on follow.
5. **P2 — "Unknown" is flattened into empty strings** in normalised provider records
   (`openalex.py:63-75`), and filtering is aggregate-only (`filtered_out`,
   `homefeed.py:273-279`). Recommend nullable/absent sentinels and per-reason counts if
   the UI needs to distinguish absent from none.
6. **P3 — Dedupe loses provenance/ambiguity.** `_dedupe` drops later records silently,
   does not count them, and title-only matching ignores year/author
   (`homefeed.py:55-56,161-170`). Recommend counting deduped records and recording the
   stable key that won.
7. **P3 — "Verification status" is not a payload field.** `DATA_SOURCES.md:122` claims it
   for every displayed metric; the feed exposes only source + retrieval time + cached/
   stale + a prose disclaimer (`homefeed.py:207-221`). Recommend an explicit per-item
   `verification: "provider-metadata"` marker.
8. **P3 — Placeholder contact in the polite pool.** `CONTACT_EMAIL = "haxno@local"`
   (`base.py:17`) is not a deliverable address, although the code carries a
   `TODO(commercial)` (`base.py:15-16`). Crossref's polite pool expects a real contact
   (`DATA_SOURCES.md:15`). This is honest but operationally weak; not feed-specific.
9. **P3 — Dead/unused helper.** `_cache_get_any` (`homefeed.py:78-87`) has no caller in
   the inspected file; external use is unchecked. Clean-up candidate, not a defect.

## 3. Files inspected

- `.handoff/tasks/T-107.json` — contract, acceptance criteria, restricted paths.
- `research_hub/homefeed.py` — full read, 436 lines. Primary evidence for feed caching,
  personalisation, dedupe, demo exclusion, disclosure and payload shape.
- `research_hub/sources/openalex.py` — full read, 293 lines. Feed query construction,
  feed record normalisation, author/ORCID extraction, DOI prefix stripping.
- `research_hub/sources/crossref.py` — full read, 69 lines. DOI lookup/search path and
  DOI/ISSN passthrough.
- `research_hub/sources/base.py` — full read, 55 lines. `clean_doi`, `get_json`,
  `SourceError`, contact/UA handling.
- `research_hub/orcid.py` — full read, 404 lines. ORCID normalisation/checksum, import
  dedupe, demo exclusion, provenance payload, paid-mode helpers.
- `DATA_SOURCES.md` — full read, 146 lines. Registry claims, feed policy, ORCID policy,
  standing provenance rules.
- `tests/test_research_hub.py` — grep only (17 matching test-function lines); no test body
  was read.

Not opened: `.env*`, `data/documents/**`, any `data/*.db`, `research_hub/journal*.py`,
`research_hub/db.py`, static/UI files, `docs/design/research-home/**`, `ARCHITECTURE.md`.
No shell command was used. No provider request was made.

## 4. Files changed

- `.handoff/agents/research-data-specialist/T-107.md` — created, then replaced with this
  final report. This is the only file written.

No application code, tests, configuration, database or design document was modified.

## 5. Decisions made

- **No network check was run.** The task permitted a bounded identifier check but did not
  require one. Normalisation/validation gaps are provable from code paths; a live DOI
  lookup would only show whether one chosen identifier resolves, not whether validation
  exists. This is recorded as not run, not as a provider failure.
- **Only listed input files were read.** `research_hub/**` and
  `docs/design/research-home/**` are restricted; the input-document list is treated as the
  explicit exception. Files outside that list were left unread and their claims are marked
  unchecked.
- **Documentation claims were not treated as facts.** Where `DATA_SOURCES.md` asserts a
  behaviour, the code was cited separately; divergences are reported (notably ORCID
  normalisation coverage and the notes-derived query path).
- **Test names are not treated as passing evidence.** They show intended coverage only;
  section 7 reports zero executed tests.
- **The notes-to-query path is classified as a privacy/disclosure risk, not a proven
  licence breach.** Whether it violates a provider term depends on the query content and
  the provider's terms; that judgement needs the owner and a UI review.
- **No severity inflation:** P1 is reserved for the user-content egress path; P2 for
  identifier/validation correctness; P3 for provenance polish and dead code.

## 6. Tests executed

None. No unit, integration, UI or provider test was run. No live identifier check was
performed. The only test-related action was a read-only grep for test-function names in
`tests/test_research_hub.py`, which is not an execution.

## 7. Actual test results

- Tests run: **0**. Passed: 0. Failed: 0. Skipped: 0.
- Live provider checks run: **0**. No HTTP status, timestamp or provider response exists to
  report for this task.
- Test-function name matches found by grep: **17** (listed in section 2G). Their bodies
  and assertions were not read; no claim is made that they pass or that they cover the
  identified gaps.

## 8. Limitations

- Test bodies/assertions were not read, so test coverage is "name exists", not "behaviour
  verified". This matters for demo exclusion, stale-cache labelling and dedupe claims.
- `research_hub/journals.py` was not read. `build_queries(paper)` may use more fields
  (e.g. abstract or notes) than the title/venue visible at the call site; the query-egress
  finding is therefore a lower bound, not a complete inventory.
- `research_hub/db.py` and the SQLite schema were not inspected. Per-user `WHERE`
  clauses, the `search_cache` uniqueness constraint and the `followed_authors` unique
  constraint are unchecked. `_cache_get_any` external usage is unchecked.
- Routes/templates/static UI were not inspected. How `errors`, `cached`, `stale`,
  `filtered_out`, empty strings and demo rows are rendered is unknown.
- No live OpenAlex/Crossref/ORCID response was observed. Statements about actual DOI
  formats, author-ID casing and ORCID formats are inferences from adapter code and
  documentation, not observed provider payloads.
- ORCID consent enforcement and paid-mode enforcement are described in docstrings but
  were not traced to the route layer.
- `ARCHITECTURE.md` and `docs/design/research-home/**` were not read (design docs are
  restricted); any architectural intent there is unchecked.
- The 8-call read/glob/grep budget was fully consumed, so no additional file could be
  opened in this session.

## 9. Dependencies

- No blocking dependency for this report.
- To close the P1 finding: access to the feed UI copy and an owner decision on whether
  private notes may be reduced to provider queries.
- To close P2 findings: `research_hub/journals.py` (query derivation) and the route layer
  for ORCID consent/paid-mode checks.
- To validate field-level provenance claims: `research_hub/db.py` schema and the response
  serialisation/UI layer.
- A live bounded identifier check remains available but was not needed and was not run;
  it would depend on network access and should record exact identifier, URL, timestamp and
  HTTP outcome.

## 10. Recommended next action

Orchestrator: open a follow-up implementation task (P1) to either exclude `notes` from
`_focus_queries` or gate it behind explicit consent with matching UI disclosure; add
regression tests for (a) notes-derived text never becoming a provider query, (b) malformed
DOI rejection before any request, (c) `doi:`/URL-prefixed DOI collapsing to one dedupe
key, and (d) ORCID checksum rejection on the follow path. Then re-run this audit with
`journals.py`, the route layer and the UI in scope, plus one bounded live DOI lookup if
the owner wants observed provider evidence.
