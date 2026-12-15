# T-103 — Private-data and access-control security review (Research Home)

- **Task:** T-103 — Private-data and access-control requirements for Research Home
- **Agent:** security-reviewer (independent of the builder)
- **Date:** 2026-12-09
- **Artifact:** `.handoff/agents/security-reviewer/T-103.md` (only file written)
- **Status:** security review, **not** an approval. No finding is closed because it is reported.

**Handling note.** This document contains no secret value, no manuscript text and no personal
record. No `.env*`, `data/documents/**` or `data/*.db` file was opened. Where a control could
not be verified without restricted access, the finding says so instead of guessing.

**Evidentiary classes used throughout** (`CODE` = read in current source at the cited line;
`DESIGN` = follows from a documented decision or an absent decision, no code line exists yet;
`DEPLOY` = correct locally, insufficient at the TLS/proxy boundary):

| Class | Meaning for the reader |
|---|---|
| CODE | Reproducible by inspection; the cited lines exist in the working tree now. |
| DESIGN | A pre-implementation gate. Not a bug today; becomes one the moment the surface ships without the control. |
| DEPLOY | An obligation that only exists once the app leaves loopback (Phase 9a). |

---

## A. Trust boundaries

The Research Home design adds four surfaces — **feed**, **personalisation**, **follows**,
**collaboration** — on top of the existing single-user library. Each crosses a boundary that
needs a named, server-side control.

| # | Boundary | Untrusted side → trusted side | Data crossing | Required control | Verified state |
|---|---|---|---|---|---|
| TB-1 | Browser → API | User JSON, query strings, headers, uploads | Anything the user types | Schema/range validation, size caps, authn + CSRF on unsafe methods | Partly verified; see SR-01/SR-07 |
| TB-2 | Request → principal | Session cookie `rh_session`, CSRF cookie `rh_csrf` | Identity | Opaque session token stored hashed; `HttpOnly`; `SameSite`; constant-time CSRF compare | **Verified** (`auth.py:456-513`, `app.py:97`) |
| TB-3 | User A → User B's objects | `paper_id`/`document_id`/`note_id`/`project_id` in the path | Private manuscripts, notes, library rows | Object-level owner check on **every** read/write, keyed to the authenticated `user_id` | Verified on reviewed paths; see SR-12 |
| TB-4 | App → metadata providers | DOI/ISSN/ORCID, user-typed search, locally derived bigrams | Public identifiers **plus the fact of the query** | Fixed host allowlist, identifier/shape validation, no titles/abstracts/text, bounded retries | Verified for identifiers (SR-05); privacy caveat SR-03 |
| TB-5 | App → filesystem | Uploaded bytes, extracted text | Private manuscripts | Extension + magic bytes + size cap; storage outside web root; authenticated download | Documented + mount verified (`app.py:775,1327`); see SR-10 |
| TB-6 | App → logs/errors | Exceptions, provider errors | Must never include text, tokens, secrets | Generic client errors, redaction at the log boundary | Partially verified; SR-11 |
| TB-7 | Collaborator → shared object | Membership claims | Shared manuscripts/annotations | Explicit membership/role check per object, re-read server-side | **Does not exist** — SR-04 |
| TB-8 | Operator → config | Environment | Provider keys, proxy trust | No secret in source; no echo; explicit proxy trust | **No signing secret exists** (§B.6); proxy trust is SR-01/SR-02 |

**Boundary conclusion.** TB-1, TB-2, TB-3 and TB-5 are exercised by the shipped product and
are materially better than the prior preserved analysis implied. TB-4 is the only boundary
where data legitimately leaves the machine and is where the real privacy question sits. **TB-7
has no implementation at all** — the home rail in `app.js:792-825` renders deadlines, follow
suggestions and a source note, and no project/collaboration card. Collaboration is therefore
reviewed as *unbuilt*, not as *built insecurely*.

---

## B. Controls verified as working

A review that only lists defects is not evidence of a review. These were checked against the
current tree and are sound; the findings that follow should be read against them.

### B.1 Password storage and verification — CODE
`auth.py:57-74`. `hashlib.scrypt` with a 16-byte random salt per user, parameters
`n=2**14, r=8, p=1`, and `hmac.compare_digest` for verification. Failed parse returns
`False` rather than raising. No password is logged or returned.

### B.2 Session model — CODE
`auth.py:466-513`. Tokens are `secrets.token_urlsafe(32)`; **only the SHA-256 digest is
persisted** (`create_session` at 470-485; lookup at 488-501 checks revocation and expiry).
Logout revokes (`504-513`); password reset revokes all sessions (`228`). A database leak
yields digests, not usable cookies.

### B.3 CSRF is centralised and constant-time — CODE
`auth.py:456-461` implements double-submit with `hmac.compare_digest` (rejects empty values).
`app.py:97` calls `auth.csrf_matches(request.cookies.get(auth.CSRF_COOKIE, ""), …)` from the
shared request guard that also resolves the client IP at `app.py:86`, i.e. the check is
**not** opt-in per handler. `app.js:29-30` sends the `rh_csrf` cookie value as
`X-CSRF-Token` on API calls. Exempt paths are documented as setup/login/invite-registration
(`SECURITY_AND_COMPLIANCE.md:23-25`); that allowlist is the only place a new route can
accidentally escape it, so it must stay an explicit constant.

### B.4 Follows are private and user-scoped — CODE
`homefeed.py:387-394` (`WHERE user_id = ?`), `427-434` (`DELETE … AND user_id = ?`),
`301-313` (the following feed is built only from the caller's own follow rows). No public
follower count, no cross-user list. This matches the documented promise
(`SECURITY_AND_COMPLIANCE.md:75-83`).

### B.5 Identifier validation blocks URL/SSRF injection — CODE
`homefeed.py:44,372-376`: a followed author id must match `^(https?://openalex\.org/)?(A\d+)$`
and is rebuilt as `https://openalex.org/A…`. User input never becomes a host or path. This is
the correct shape for TB-4 and should be copied by every future provider call.

### B.6 There is no cookie-signing secret to leak — CODE (design-level positive)
Sessions are opaque random tokens validated against SQLite; there is no `SECRET_KEY`, no JWT
and therefore no forgeable-signature class of bug. The common "default signing key ships to
production" finding **does not apply here** and is withdrawn from the prior hypothesis. The
remaining secret surface is any future provider key, and `SECURITY_AND_COMPLIANCE.md:45`
already restricts those to a git-ignored `.env`.

### B.7 Upload serving boundary — CODE + documented
`app.py:1327` mounts **only** `/static`; `app.py:775` serves a document through
`FileResponse` with an explicit media type inside a handler (not a static mount).
`SECURITY_AND_COMPLIANCE.md:36-41` records the extension whitelist, magic-byte sniffing,
25 MB cap, sha256 dedupe, storage outside web-served directories and path-traversal-resistant
names. So the "uploads must not be web-served" rule is met **provided** the documents
directory stays outside `STATIC_DIR`; that containment is the one thing this review could not
re-check without reading `storage.py` (SR-10).

### B.8 Owner scoping on the literature paths — CODE
`literature.py:254,447-449,536-544,643-655,752-764`: `get_paper`, `_require_paper`,
`get_item`, `get_matrix` and `update_row` all take `user_id` and include it in the `WHERE`
clause. `save_item` refuses to link a `paper_id` the caller does not own (`491` +
`447-449`). Dynamic `SET` clauses use **allowlisted column names**, not user keys
(`auth.py:157-167`, `literature.py:547-565`) — safe by construction.

---

## C. Findings

Ordered by severity. "Design gate" findings are blockers for the phase that introduces the
surface, not exploitable defects in today's build.

### SR-01 — `Secure` cookie and HSTS depend on proxy-scheme detection

- **Severity:** Medium · **Class:** DEPLOY · **Confidence:** high
- **Evidence:** `SECURITY_AND_COMPLIANCE.md:26-28` ("HSTS and Secure cookies are added when
  the request is HTTPS"), `:133` (no HTTPS today); `app.py:39` documents `RH_TRUST_PROXY=1`
  "on the VPS where nginx overwrites X-Forwarded-For"; `app.py:86` derives the client host.
- **Scenario:** TLS terminates at Caddy/nginx and forwards plain HTTP. Unless the app is told
  to trust the forwarded scheme, `request.url.scheme` is `http`, so the session cookie is
  issued **without** `Secure` and HSTS is omitted. The cookie then crosses the proxy hop and
  any TLS-stripping path in clear text. A mis-set `RH_TRUST_PROXY` produces this silently —
  nothing fails, the app just looks healthy.
- **Remediation (bounded):** In the deployment profile, set the cookie `Secure` attribute from
  an explicit config flag (`RH_COOKIE_SECURE=1`) rather than inferring it per request, and
  assert at startup that it is on when `RH_TRUST_PROXY=1`. Add a staging check that
  `Set-Cookie` for login contains `Secure; HttpOnly; SameSite=Lax`. Document the flag in
  `SECURITY_AND_COMPLIANCE.md` next to the existing gap row.
- **Status:** open — deployment-phase precondition, not a code defect today.

### SR-02 — Client IP is proxy-dependent; throttling and audit inherit that trust

- **Severity:** Medium · **Class:** DEPLOY (with a CODE component) · **Confidence:** medium-high
- **Evidence:** `app.py:39,86`; throttle key `auth.py:384-386`
  (`"login|" + identifier + "|" + ip`), `auth.py:400-402`; documented gap
  `SECURITY_AND_COMPLIANCE.md:134`.
- **Scenario (a):** If `X-Forwarded-For` is trusted from any peer, an attacker sets a random
  value per request and the 5-failures/15-min lockout never triggers; the same spoofed value
  lands in `admin_audit.ip`. **(b)** If the header is *not* trusted behind the proxy, every
  client shares the proxy IP, so one attacker can lock a known username for everyone behind
  that address. **(c)** The key is per `(identifier, ip)`, so **credential stuffing across many
  usernames from one address is not throttled at all** — only 5 attempts per individual
  username are.
- **Remediation (bounded):** Trust `X-Forwarded-For` **only** when the direct peer is the
  configured proxy (compare `request.client.host` to a configured CIDR), and take the
  right-most untrusted hop. Add a per-IP attempt counter independent of the identifier, plus
  a short exponential backoff per account. Keep the edge rate limit from `:134` as the real
  control. Never write a raw, unvalidated header value into the audit table.
- **Status:** open — must be resolved before external exposure.

### SR-03 — Feed personalisation sends bigrams derived from private notes and unpublished manuscript metadata

- **Severity:** Medium · **Class:** DESIGN (privacy) · **Confidence:** high
- **Evidence:** `homefeed.py:116-140` builds up to two phrases from `db.list_papers(...)`
  (`journals.build_queries(paper)`, 128-131) **and from library `title + tags + notes`**
  (`133-139`); `homefeed.py:248-252` transmits them as `search=q` to OpenAlex. Documented as
  "up to two locally derived two-word phrases" at `SECURITY_AND_COMPLIANCE.md:75-79`.
- **Scenario:** A researcher's private library note ("unpublished competitor assay fails")
  or an unpublished manuscript title is reduced to a bigram and sent to OpenAlex. The
  two-word cap limits fidelity but does not remove the leak: rare bigrams are close to
  unique, and the query is attributable to the deployment's egress IP and timing. The user
  never takes an explicit action for this call — opening the home page is enough.
  This does **not** violate the letter of the privacy commitment (manuscripts are not sent to
  an *AI provider*, and only phrases leave), but it violates the reasonable expectation that
  private notes are not query material.
- **Remediation (bounded):** (1) Remove `item.get("notes")` from the derivation at
  `homefeed.py:134-136` — use title/tags only, or nothing. (2) Show a one-time, explicit
  "personalisation sends two short phrases to OpenAlex" disclosure with an off switch before
  the first personalised call, mirroring the ORCID consent pattern
  (`SECURITY_AND_COMPLIANCE.md:96-99`). (3) Keep the two-phrase + 120-char caps and record
  the exact sent phrases in the local response so the user can audit them (already returned
  as `queries`, `homefeed.py:289`).
- **Status:** open — design change; the highest-value privacy fix in this review.

### SR-04 — No project/membership/ACL model exists; collaboration is a design gate

- **Severity:** **High as a design gate** (no exploit today; the surface is unbuilt) ·
  **Class:** DESIGN · **Confidence:** high
- **Evidence:** the home rail actually rendered by `app.js:792-825` contains deadlines,
  "Researchers to follow" and a source note — **no collaboration/project block**. No
  `projects`/`project_members` table or membership check appears in the reviewed data paths
  (`homefeed.py`, `literature.py`); the prior preserved run independently recorded
  collaboration as placeholders. Design intent is stated in the Research Home design brief
  (read in the prior run; not re-read here).
- **Scenario (first implementation that guesses):** a "shared with me" list is built as
  `SELECT * FROM papers WHERE shared = 1`, so every user sees every shared manuscript; or the
  SPA hides a project card for non-members while `GET /api/projects/{id}/manuscripts` has no
  membership check. **UI hiding is not access control** — the payload has already left the
  server.
- **Remediation (bounded, ordered):**
  1. `projects(id, owner_user_id, …)` and
     `project_members(project_id, user_id, role, added_by, added_at)` with
     `UNIQUE(project_id, user_id)` and `role IN ('owner','editor','viewer')`.
  2. One decision point — `require_project_role(user_id, project_id, minimum_role)` — called
     by **every** project / manuscript / annotation route, reading membership from the DB per
     request (never from a client claim, never from a JWT claim).
  3. Returning **404** for non-members, so object existence is not confirmed.
  4. Member/role changes are owner-only and CSRF-protected; the audit row records actor,
     target and action but not manuscript content.
  5. Until (1)–(3) land, the rail renders an explicit "not available in this build" state and
     is **never** populated by filtering `/api/feed` client-side.
- **Status:** open — hard gate. Do not merge shared endpoints before the ACL and its
  two-user tests exist.

### SR-05 — Global cache keys expose the interest set (public payloads, private queries)

- **Severity:** Low–Medium · **Class:** CODE · **Confidence:** high
- **Evidence:** `homefeed.py:59-61` (`"feed:" + sha256(kind + payload)`), used at
  `:230-231` and `:316-317`; `literature.py:46-48` (`provider|query|limit`), used at `:159`.
  No `user_id` in either key. `homefeed._present` correctly attaches **the requesting user's**
  follows/usage, so the response body is not cross-contaminated.
- **Scenario:** the cached payload is public provider metadata, so this is **not** a
  manuscript leak. What leaks is behavioural: the cache is a process-wide record that some
  user recently searched a given term (row presence and hit latency), and rare queries are
  effectively unique. If a future diagnostics or "recent searches" view ever reads
  `search_cache`, one user's interests appear in another's session. The prior run rated this
  Low–Medium; that rating stands for the *literature* cache, while the *feed* key is a hash of
  the caller's own phrases (a hit requires identical phrases), so its exposure is smaller.
- **Remediation (bounded):** either namespace keys with `user_id` for anything derived from
  personalisation, **or** restrict the shared cache to identifier-only lookups and state that
  in a comment at both key functions. Never surface cache provenance (hit/miss, timestamps,
  raw keys) to the client. Add a max-entry/TTL bound so the table cannot grow unbounded.
- **Status:** open — document the choice or namespace it.

### SR-06 — Follow cap is check-then-insert; duplicates can surface as 500

- **Severity:** Low · **Class:** CODE · **Confidence:** high
- **Evidence:** `homefeed.py:404-407` (existing check), `:408-410` (cap check), `:411-419`
  (insert). The `MAX_FOLLOWS = 20` cap at `:29` is enforced only by the earlier `len(...)`.
- **Scenario:** two concurrent follow requests for two *different* authors both pass
  `len < 20` and both insert, so the account ends at 21 — a cap bypass of one (or N under
  enough concurrency). Two concurrent requests for the *same* author both pass the duplicate
  check; the unique index rejects one, and the raw `sqlite3.IntegrityError` can surface as a
  500 if the handler does not map it, which is a small information-disclosure/robustness bug.
- **Remediation (bounded):** replace check-then-insert with a single guarded
  `INSERT … SELECT … WHERE (SELECT COUNT(*) …) < 20`, and catch the integrity error to return
  a typed 409/422 ("already following"). Never serialise the DB exception to the client.
- **Status:** open — low priority; fix with the feed hardening pass.

### SR-07 — Quota increment happens before the cap check

- **Severity:** Low · **Class:** CODE · **Confidence:** high
- **Evidence:** `literature.py:96-117`. The increment is a single atomic
  `INSERT … ON CONFLICT DO UPDATE SET calls = calls + 1` (`101-104`) — **this is not a naive
  read-modify-write**, and the prior preserved analysis was imprecise on that point. The
  residual issue is ordering: the counter is incremented first, read second (`105-107`), and
  compensated by a decrement if over the cap (`108-112`).
- **Scenario:** N concurrent requests all increment past `DAILY_CALL_LIMIT` before any of them
  observes the overage, so up to N real provider calls are made over budget; the compensating
  decrement can also race with another increment, leaving the stored count off by one. Impact
  is a free-tier quota overshoot and skewed usage display, not a data breach.
- **Remediation (bounded):** use a conditional update — `UPDATE api_usage SET calls = calls + 1
  WHERE user_id=? AND day=? AND provider=? AND calls < ?` — and treat `rowcount == 0` as
  "quota exhausted" after an `INSERT … DO NOTHING` bootstrap. Delete the compensating path.
  Add a two-thread test.
- **Status:** open — low priority.

### SR-08 — `_cache_get_any` bypasses expiry and is unused

- **Severity:** Low · **Class:** CODE · **Confidence:** high
- **Evidence:** `homefeed.py:78-87` selects from `search_cache` **without** the
  `expires_at > now` filter that `_cache_get` applies at `:70`. No caller exists in the
  reviewed file.
- **Scenario:** dead code today. If a future "show stale results" path wires it in, provider
  records that should have expired (retracted or superseded metadata) are served with a
  `retrieved_at` that looks current, and the documented 6-hour cache bound
  (`homefeed.py:27`, `SECURITY_AND_COMPLIANCE.md:81`) silently stops being true.
- **Remediation (bounded):** delete the function, or rename it `_cache_get_ignoring_expiry`
  and require the caller to mark the response `stale=True` and expose the real
  `retrieved_at`. Add a unit test that an expired row is not returned by the normal path.
- **Status:** open — hygiene.

### SR-09 — XSS safety rests on an escape convention across many `innerHTML` sinks

- **Severity:** Low–Medium · **Class:** CODE / DESIGN · **Confidence:** medium
- **Evidence:** escaping is applied correctly in the verified rail renderer
  (`app.js:796-809`: `esc(d.title)`, `esc(a.display_name)`, `esc(a.institution)`), and
  `SECURITY_AND_COMPLIANCE.md:44` states every rendered user value passes an escape helper;
  a CSP is sent (`:26-27`). But the feed/rail is painted with `innerHTML` at
  `app.js:853-854`, and provider-derived error text reaches `innerHTML` at `:874` and
  `:3327`.
- **Scenario:** one missed `esc()` on a title imported from Crossref/OpenAlex becomes stored
  XSS on the app origin. Same-origin script defeats CSRF (it can read `rh_csrf`) and can call
  every API as the victim. The `HttpOnly` session cookie survives, but the attacker does not
  need the cookie — they need the origin.
- **Remediation (bounded):** render new feed components with `textContent`/`createElement`,
  or route every interpolation through a single `h()` helper that escapes by default; add a
  fixture with a malicious title (`<img src=x onerror=…>`) to the UI test set. Keep the CSP;
  add `require-trusted-types-for 'script'` if the browser matrix allows it.
- **Status:** open — verify `errBox()` escapes its argument before treating `:874` as safe.

### SR-10 — Upload hardening is documented; directory containment and malware scanning are unverified gaps

- **Severity:** Low · **Class:** DEPLOY / CODE check · **Confidence:** medium
- **Evidence:** controls at `SECURITY_AND_COMPLIANCE.md:36-41` (extension whitelist, magic-byte
  sniff, 25 MB, sha256 dedupe, storage outside web-served directories, authenticated
  downloads). Static mount verified as `/static` only (`app.py:1327`); download via
  `FileResponse` in a handler (`app.py:775`). Malware scanning is an explicit gap
  (`SECURITY_AND_COMPLIANCE.md:135`).
- **Scenario:** if `DOCUMENTS_DIR` is ever configured under `STATIC_DIR` (a plausible
  deployment mistake when paths move to the VPS), every manuscript becomes fetchable without
  auth by guessing a hashed filename; the 25 MB cap also does not bound *extraction* cost, so
  a crafted PDF can stall the single worker (8 GB laptop).
- **Remediation (bounded):** at startup, assert
  `os.path.commonpath([DOCUMENTS_DIR, STATIC_DIR]) != STATIC_DIR` and fail closed; cap PDF page
  count before extraction; add the Phase 9 malware scan hook. Add a test that
  `GET /static/<any document name>` returns 404.
- **Status:** open — one startup assertion closes the severe variant.

### SR-11 — Error and log paths need an explicit no-content rule

- **Severity:** Low · **Class:** DESIGN · **Confidence:** medium
- **Evidence:** provider failures are surfaced as fixed strings (`literature.py:113-115`), and
  `QuotaExceeded`/`SourceError` text is safe — but `SourceError` construction was not read,
  and `app.js:874`/`:3327` render error text into the DOM. The raw DB exception path in SR-06
  is the realistic leak.
- **Scenario:** a `sqlite3` error containing a SQL fragment or a bound manuscript title is
  returned to the client and rendered. Separately, `logger.exception(...)` on a failed
  extraction could write manuscript text into a log file that is later copied into a bug
  report.
- **Remediation (bounded):** one exception handler that returns a correlation id and a fixed
  message for 5xx; log exception type + stack at ERROR without request bodies; add a redaction
  list for `authorization`, `cookie`, `x-csrf-token`; never log upload bytes or extracted text.
  State in `SECURITY_AND_COMPLIANCE.md` that logs are local-only.
- **Status:** open — design obligation.

### SR-12 — Child-row ownership invariant is implicit (prior-run citation, unverified here)

- **Severity:** Low · **Class:** CODE (unverified) · **Confidence:** low
- **Evidence:** prior preserved run reported that `db.get_paper` loads events by `paper_id`
  only at `db.py:595-597`. This retry did **not** re-read `db.py`, so the line number is
  carried forward as evidence to confirm, not as a confirmed defect. The reviewed accessors in
  `literature.py` are correctly owner-scoped (§B.8).
- **Scenario:** if an event/annotation write path accepts a parent `paper_id` without checking
  ownership, a second user can attach a row to another user's paper and later read it through
  the paper view (`SELECT … WHERE paper_id = ?`).
- **Remediation (bounded):** make the child insert validate parent ownership in the same
  transaction, or join through the owner-scoped parent on read. Document the invariant at the
  accessor and add a two-user test. Do this **before** collaboration annotations exist.
- **Status:** open — confirm, then fix or document.

### SR-13 — Login/registration throttling is single-instance SQLite only

- **Severity:** Info · **Class:** DEPLOY · **Confidence:** high
- **Evidence:** `auth.py:30-33,382-421`; acknowledged gap
  `SECURITY_AND_COMPLIANCE.md:134`.
- **Scenario:** counters reset with the DB and do not see distributed attempts; on the VPS,
  rotating source addresses bypass the in-app limit.
- **Remediation (bounded):** keep the in-app limit as defence in depth and add a reverse-proxy
  rate limit on the login route with a documented threshold. Re-check after Phase 9a.
- **Status:** open — deployment obligation.

### SR-14 — `/healthz` is unauthenticated; the no-data rule must be a test

- **Severity:** Info · **Class:** CODE check · **Confidence:** high
- **Evidence:** `SECURITY_AND_COMPLIANCE.md:85-88` documents that `/healthz` exposes only
  status/version/DB check/disk/uptime/time, with `Cache-Control: no-store`.
- **Scenario:** a future convenience field (`user_count`, `last_error`, a path) turns an
  unauthenticated probe into a reconnaissance endpoint once the app is public behind Caddy.
- **Remediation (bounded):** assert the exact key set of the `/healthz` JSON in a test, so a
  new field fails CI. Keep it free of paths, counts, messages and tokens.
- **Status:** open — cheap regression guard.

---

## D. Design requirements for the four Research Home surfaces

These are requirements, not defects. They are the checklist the implementation review will
test against.

### D.1 Feed
- Return only rows owned by the authenticated `user_id`; personalisation inputs are read
  server-side for that user, never accepted from the client as a filter that widens results.
- Bounded pagination; no unbounded `SELECT *`; no manuscript text embedded in feed items.
- Opening a manuscript goes through the owner-scoped read path — that is the audit boundary.

### D.2 Personalisation
- Signals (views, saves, follows) are personal data: stored per user, never aggregated across
  accounts, never sent to a provider (§SR-03 fixes what is sent today).
- Cache keys derived from personalisation are namespaced or explicitly documented (SR-05).
- "Why am I seeing this?" is answerable from local data only.

### D.3 Follows
- A follow is a directed edge owned by `follower_user_id`; visible only to its owner in the
  beta. Making a follow graph public would be an owner decision recorded in the brief.
- The cap is enforced atomically (SR-06) and the endpoint is CSRF-protected (already central).

### D.4 Collaboration
- Membership is an explicit row, not a `shared` flag on the document (SR-04).
- Every shared-object route resolves the caller's role server-side before returning bytes;
  404 for non-members.
- Role changes are owner-only, audited locally without manuscript content, and CSRF-protected.
- The rail has its own membership-scoped endpoint and degrades honestly when the ACL is
  absent. **It must never be hydrated from `/api/feed` and filtered in the client.**

---

## E. Corrections to the prior preserved analysis

Independent review is only credible if it reports where it disagrees with the earlier pass.

| Prior claim | This review |
|---|---|
| `consume_quota` is read-modify-write (`literature.py:96-117`) | **Imprecise.** The increment is atomic `ON CONFLICT DO UPDATE` (`:101-104`). The defect is increment-before-cap-check plus a compensating decrement. Severity stays Low. |
| Global `search_cache` is Low–Medium with personalised terms | **Partly right.** `homefeed._present` attaches the *caller's* follows/usage, so no cross-user body leak. Exposure is interest-set/timing metadata — Low–Medium for `literature.py`, smaller for the feed key. |
| Login throttling is the only auth gap | **Incomplete.** The bigger deploy risks are proxy-scheme-dependent `Secure` (SR-01) and spoofable/mis-scoped client IP (SR-02). |
| A cookie-signing secret may have a source default | **Withdrawn.** There is no signing secret; sessions are opaque DB-backed tokens (§B.6). No secret default exists to find. |
| Uploads are hardened | **Confirmed**, with the caveat that directory containment is a startup assertion waiting to be added (SR-10). |

---

## F. Residual risk and what this review does not prove

- No dynamic testing, no live traffic, no browser run: this is source and design inspection.
- `ARCHITECTURE.md` and the design documents were read in the first (failed) run and are cited
  only where the current code corroborates them; they were not re-opened in this retry.
- Only five lines of `app.py` were inspected (the CSRF guard, client IP, cookie set, mount,
  download). The inference that CSRF is centrally enforced rests on `app.py:97` sitting in the
  shared request path together with `:86`; a per-handler bypass elsewhere is possible and
  should be excluded by the route-table test recommended in §D.
- `storage.py` was not read; upload containment is documented, not proven.
- A clean review of the *current* build is not a prediction that future surfaces are safe.
  SR-04 is the gate that matters for the collaboration phase.

---

## G. Handoff report

## 1. Task ID

T-103 — Private-data and access-control requirements for Research Home.

## 2. Work completed

Produced a bounded security review of the Research Home design direction: eight trust
boundaries; verification of eight existing controls (password hashing, opaque hashed
sessions, centralised constant-time CSRF, private follows, identifier validation, no signing
secret, upload serving boundary, owner-scoped literature accessors); fourteen findings with
severity, evidence class and bounded remediation; design requirements for feed,
personalisation, follows and collaboration; and five explicit corrections to the prior
preserved analysis. No source or design document was edited.

## 3. Files inspected

Read this session (lines verified):
- `.handoff/tasks/T-103.json`, `.handoff/failures/T-103-session-summary.md`
- `research_hub/auth.py` (1-539), `research_hub/homefeed.py` (1-436),
  `research_hub/literature.py` (1-803)
- `SECURITY_AND_COMPLIANCE.md` (1-163)
- `research_hub/static/app.js` (790-889, plus a targeted grep for `innerHTML|csrf`)
- `research_hub/app.py` via targeted grep (lines 39, 86, 97, 109, 331, 775, 1327)

Cited but **not re-read** this retry (prior-run evidence, flagged in the finding):
`ARCHITECTURE.md`, `docs/design/research-home/HOMEPAGE_DESIGN_BRIEF.md`,
`HOMEPAGE_WIREFRAME.md`, `DESIGN_SYSTEM.md`, `UI_AUDIT.md`,
`research_hub/db.py:595-597`, `research_hub/storage.py`.

Not opened: `.env*`, `data/documents/**`, `data/*.db`.

## 4. Files changed

`.handoff/agents/security-reviewer/T-103.md` only.

## 5. Decisions made

- Treated collaboration as **unbuilt** (verified: the rail has no collaboration card) and made
  the membership/ACL model a hard gate rather than inventing a code defect.
- Withdrew the "default signing key" hypothesis after verifying that sessions are opaque,
  DB-backed, hashed tokens with no signing secret.
- Downgraded the global-cache finding after confirming `_present` attaches the *requesting*
  user's follows/usage, so the cached body does not cross users; the residual issue is
  interest-set/timing metadata.
- Corrected the prior claim that `consume_quota` is a naive read-modify-write: the increment
  is atomic; the defect is check-ordering and compensation.
- Refused to treat UI hiding as access control; every shared-object requirement is
  server-side and 404-on-deny.
- Left the contract validator to the orchestrator because shell access is reserved on this
  retry; no test is claimed as passed.

## 6. Tests executed

None. This is a read-only review task; no code was modified. The contract's validator
(`python scripts/agent_handoff.py check-report --task-id T-103 --report
.handoff/agents/security-reviewer/T-103.md`) was **not** executed by this agent. The
two-user and malicious-title tests recommended in §D/SR-09 are proposed, not written.

## 7. Actual test results

Not applicable — no tests were run, so no result is reported. Nothing in this document should
be read as a passing test or as a fixed vulnerability. Findings labelled "unverified" carry
prior-run line numbers that must be confirmed before being treated as confirmed defects.

## 8. Limitations

- Static review only; no runtime, browser, proxy or TLS evidence.
- Only five `app.py` lines inspected; CSRF centralisation is inferred from the shared guard
  (`app.py:86,97`) and must be proven by a route-table test.
- `storage.py` and `db.py` were not opened this retry; upload containment and the child-row
  invariant are documented/prior-run claims, not verified code.
- Design documents were not re-read; design citations are limited to what the code
  corroborates and to `SECURITY_AND_COMPLIANCE.md`, which was read in full.
- Severity is judged from source and documented deployment posture; it is not a CVSS score.
- This document is a review, not an approval. Reporting a finding does not fix it.

## 9. Dependencies

- **Builder:** land any accepted remediation; this reviewer does not edit code.
- **Owner decisions:** whether follows stay private (current default), the follow cap, the
  role matrix (`owner`/`editor`/`viewer`), and whether personalised bigrams may be sent
  implicitly or require first-use consent (SR-03).
- **Orchestrator:** run `check-report`, and have the next reviewer re-read `db.py:595-597`
  and `storage.py` to clear SR-12 and SR-10's containment clause.
- **Phase 9a:** `RH_COOKIE_SECURE`/proxy trust (SR-01, SR-02), edge login rate limit (SR-13),
  upload malware scan (SR-10).

## 10. Recommended next action

Run the contract validator, then hand **SR-03 (privacy), SR-04 (ACL gate), SR-05 (cache
naming) and SR-09 (escape-by-construction)** to the builder as one change set with tests, and
schedule SR-01/SR-02/SR-10/SR-13 into the Phase 9a deployment checklist. Re-review the diff;
do not mark any finding fixed on the strength of this report alone.
