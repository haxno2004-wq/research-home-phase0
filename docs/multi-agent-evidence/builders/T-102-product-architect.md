# T-102 — Phase 1 component and API contract boundaries

**Task:** `T-102` · Phase 1 component and API contract boundaries
**Agent:** product-architect
**Date:** 2026-12-09
**Status:** COMPLETE — proposal for review; not approved, not implemented
**Write scope:** this file only. No application code, design document, schema or config was modified.

This document is a **contract**, not a design and not an implementation. It states what the
Phase 1 Research Home surface may rely on today, what it must not assume, and which decisions
belong to the owner. Where the design documents and the running backend disagree, the backend
wins and the disagreement is named here.

---

## A. Scope and non-goals

**In scope:** component boundaries, data dependencies, API responsibilities, ownership and
dependency order for the Phase 1 Research Home / "For You" surface described in
`docs/design/research-home/`.

**Out of scope:** implementing markup, CSS, JavaScript or backend changes; approving visual design;
product naming; Phase 3 features (projects, pagination, collaboration activity, notifications,
saved-state persistence inside a row).

**This document does not authorise code changes.** Every *PROPOSED* item needs an owner decision
(Section K) or a separate implementation task.

---

## B. Evidence method and confidence

| Class | Meaning |
|---|---|
| **CONFIRMED** | Read directly in this session at the cited `file:line`. |
| **INHERITED** | Recorded in `.handoff/failures/T-102-session-summary.md:18-29` or in `UI_AUDIT.md`, consistent with the code read here, but not re-read line by line in this session. |
| **PROPOSED** | My recommendation. Not present in the codebase. Requires approval. |

Two evidence caveats that shape the whole contract:

1. `UI_AUDIT.md:15` states the audit worktree had **no `.venv` and no database**, so the app was
   never started there, and `UI_AUDIT.md:29` says no browser-rendered screenshots exist. **Every
   visual claim in the design set is code-derived, not rendered.** Therefore "the design says X" is
   never evidence that X is implementable or that it looks right. Rendering evidence is a Phase 1
   verification deliverable, not something this contract can assume.
2. `UI_AUDIT.md:9` records a cross-review correction: an earlier audit missed that the live CSS
   cascade re-boxes the feed. The lesson is carried into this contract — any claim about which CSS
   rule "wins" is treated as INHERITED and must be re-verified in the browser before sign-off.

---

## C. Confirmed server-side facts the Phase 1 contract depends on

### C.1 Feed service constants (`research_hub/homefeed.py`)

| Fact | Value | Evidence |
|---|---|---|
| Feed size | `FEED_LIMIT = 20` | `homefeed.py:30` |
| Cache TTL | `CACHE_HOURS = 6` | `homefeed.py:27`, `:91` |
| Manual refresh cooldown | `REFRESH_COOLDOWN_MINUTES = 15` | `homefeed.py:28` |
| Max followed researchers | `MAX_FOLLOWS = 20` | `homefeed.py:29`, enforced `:408-410` |
| Personalised window | `PERSONAL_WINDOW_DAYS = 60` | `homefeed.py:31` |
| Broad window | `BROAD_WINDOW_DAYS = 14` | `homefeed.py:32` |
| Following window | `FOLLOWING_WINDOW_DAYS = 180` | `homefeed.py:33` |
| Interest terms | `MAX_FOCUS_QUERIES = 2` | `homefeed.py:34` |
| Author suggestions | `MAX_SUGGESTIONS = 8` | `homefeed.py:35` |

These are product constraints, not tuning knobs: `ARCHITECTURE.md:192-196` treats the 6 h cache,
15 min cooldown and per-user/provider daily quotas as bounded external-budget rules;
`HOMEPAGE_DESIGN_BRIEF.md:239` repeats them as real constraints.

### C.2 Feed construction (`homefeed.latest`, `homefeed.py:224-298`)

- Terms are derived deterministically from the user's **own** papers (demo rows excluded,
  `:126-127`), then from saved library title/tags/notes bigrams (`:133-139`); lowercased, capped at
  120 chars (`:121`).
- `mode` is `"personalized"` when terms exist, `"broad"` when none exist (`:227`).
- If terms return nothing and there is no provider error, the feed degrades to
  `mode = "broad-fallback"` and **clears `queries`** (`:258-261`, payload `:289`).
- Records are validated (`_sane`, `:143-158`: non-empty title, not retracted, `type` in
  `article|review`, 1900→today bounds) and de-duplicated by DOI else normalised title
  (`:161-170`). Rejected records are counted into `filtered_out` (`:273-279`, `:291`).
- A per-item `retrieved_at` is stamped on every clean item (`:280-281`).

### C.3 Envelope construction (`_present`, `homefeed.py:179-221`)

`latest` returns `payload` spread plus `cached`, `stale`, `cooldown_seconds`, `cache_hours`,
`refresh_cooldown_minutes`, `followed_count`, `follow_limit`, `follows`, `suggested_authors`,
`source`, `usage`, `disclaimer` (`:207-221`).

### C.4 Feed item field inventory

Items are OpenAlex records normalised by `_normalize_work` (`research_hub/sources/openalex.py:59-73`)
and `_normalize_feed_work` (`openalex.py:238-246`). **CONFIRMED in this session:**

`id`, `doi` (prefix-stripped, `openalex.py:64`), `title`, `year`, `authors`, `venue`
(`primary_location.source.display_name`, `openalex.py:60,68`), `type`, `open_access` boolean
(`openalex.py:73`), `is_retracted` (selected `openalex.py:213`), `abstract` (rebuilt from
`abstract_inverted_index`, capped 6000 chars, `openalex.py:179-186`, `:246`), `author_details[]`
with `openalex_id`/`name`/`orcid`/`institution` (consumed `homefeed.py:186-198`), and `retrieved_at`
(added by the feed layer, `homefeed.py:281`).

**INHERITED:** `publication_date`, `url`, `oa_id`, and `citations_openalex` are also on the item
(`UI_AUDIT.md:153`, consumed by `app.js:635-672`). Note the field is **`citations_openalex`**, not
OpenAlex's raw `cited_by_count`. My targeted grep of `openalex.py` did not read the literal key
assignment, so treat this as INHERITED, not confirmed.

**Contract consequence:** `url` and `oa_id` exist, so "Open publication" does **not** require the
client to construct a URL from a DOI. Prefer `url`; fall back to `https://doi.org/<doi>` only when
`doi` is present; render no link when both are absent. Never synthesise an identifier.

### C.5 The two endpoints do not share one envelope — the central Phase 1 constraint

| Field | `latest` | `following` (has follows) | `following` (no follows) |
|---|---|---|---|
| `items` | yes | yes | `[]` `:306` |
| `mode` | yes `:288` | **absent** | **absent** |
| `queries` | yes `:289` | **absent** | **absent** |
| `filtered_out` | yes `:291` | **absent** | **absent** |
| `window_days` | yes `:292` | yes `:346` | **absent** |
| `suggested_authors` | yes `:217` | **absent** | **absent** |
| `usage` | yes `:219` | **absent** | **absent** |
| `refresh_cooldown_minutes` | yes `:213` | yes `:360` | **absent** `:304-312` |
| `follow_limit` | yes `:215` | yes `:362` | yes `:310` |
| `message` | **absent** | yes `:365-366` | yes `:311` |
| `disclaimer`, `source`, `cached`, `stale`, `cooldown_seconds`, `cache_hours`, `followed_count`, `follows` | yes | yes | yes |

Evidence: `_present` `homefeed.py:207-221`; `_following_present` `homefeed.py:352-367`; early return
`homefeed.py:304-312`. There are **three** envelope variants, not two.

**Consequence:** one renderer cannot read `queries`, `suggested_authors` or
`refresh_cooldown_minutes` without a presence check. Missing must mean *unavailable* — never `0`,
`[]`, or an assumed 15 minutes.

### C.6 Refresh, cooldown and stale semantics

- A refresh inside the cooldown returns **successful cached data plus `cooldown_seconds > 0`**
  (`homefeed.py:236-240`, mirrored `:322-327`). The client must not present that as a refresh.
- `stale: true` occurs **only** when the provider failed *and* an unexpired cached payload existed
  for that exact cache key (`:283-285`, `:342-344`).
- `_cache_get` drops expired rows (`:70-71`). `_cache_get_any` exists (`:78-87`) but **no call site
  is visible in `latest` or `following`** (`:224-349`). Therefore, after the 6 h TTL a provider
  failure yields an empty feed with an error, **not** cached rows. The design's "Error (with
  cache)" state (`HOMEPAGE_DESIGN_BRIEF.md:135`, `HOMEPAGE_WIREFRAME.md:303-315`,
  `DESIGN_SYSTEM.md:348`) is only reachable inside the 6 h window. Contract-relevant, not a bug to
  fix in Phase 1.

### C.7 Provider failure reporting

Failure text goes to `errors["openalex"]` (`homefeed.py:254`, `:271`, `:337`) and
`source: "openalex"` is always present (`:218`, `:308`, `:363`). The UI can name the provider
without inventing it, satisfying `HOMEPAGE_DESIGN_BRIEF.md:135`.

### C.8 Unresolved evidence conflict: the Save endpoint

Two sources disagree and **neither can be trusted for implementation**:

- `.handoff/failures/T-102-session-summary.md:21` — "There is no `/api/feed/save`; save maps to
  `POST /api/lit/library` (`app.js:903-908`)".
- `UI_AUDIT.md:136` — "Save to library — Real; calls `/api/feed/save` (`app.js:669`, handler around
  `860-946`)".

Both cite plausible `app.js` line ranges, and `UI_AUDIT.md:9,250-257` itself documents that its
line references were materially wrong in an earlier revision. **The Save action must not be
implemented from either claim.** It is a verification precondition (K13), not a design choice.

---

## D. Route surface and shell

**CONFIRMED (line-level):** the feed route block is `research_hub/app.py:1015-1054`, with five
`homefeed` call sites — `latest` `:1017`, `:1022`; `following` `:1027`, `:1032`; `list_follows`
`:1037-1038`; `follow` `:1044`; `unfollow` `:1052`.

**INHERITED:** the exact URL path strings (`/api/feed`, `/api/feed/following`, `/api/feed/follows`),
GET-for-reads / POST+CSRF-for-writes, `/api/summary` for rail data, and the per-user follow cap
(failure record `:20-27`). The cap is independently confirmed at `homefeed.py:408-410`.

**INHERITED — route table:** `app.js:3982-4000` defines `home`, `portfolio`, `papers`,
`submissions`, `documents`, `literature`, `similarity`, `journals`, `settings`, `admin`
(`UI_AUDIT.md:42`). There is no top-level `discover` or `library` route; the wireframe's
`#/literature/discover` and `#/literature/library` are subroutes of `literature`
(`HOMEPAGE_WIREFRAME.md:343-345`). **No Phase 1 component may assume a route that is not in this
list** (`HOMEPAGE_WIREFRAME.md:358`).

**INHERITED — shell facts:** `index.html` is 147 lines; masthead `index.html:15-112`; left nav
`index.html:114-129`; `app.js` is ~4,077 lines; `style.css` is 1,851+ lines (`UI_AUDIT.md:40`,
`:53-54`). The shell also exposes a "Command Center" item linking to `http://127.0.0.1:8501`
(`index.html:105-106`, `UI_AUDIT.md:90`, `:245`).

**Consequence for K8:** the design brief requires HAXNO not to be the visible product brand
(`HOMEPAGE_DESIGN_BRIEF.md:228`), and `UI_AUDIT.md:90` recommends removing the loopback Command
Center item from the shipped product menu because it is dead on a deployed host and leaks local
infrastructure. `ARCHITECTURE.md:176-177` describes the Command Center → Hub link as an integration,
not a Hub → Control-Center nav item. **Contract:** remove it from the user-facing shell; keep the
Command Center as a separate local service.

---

## E. Phase 1 component boundaries

Five components, one owner each, one contract each. Names are proposed; the boundaries are the
deliverable.

### E.1 `FeedSource` — transport adapter (`app.js`)

- Owns: request paths, GET vs POST+CSRF, abort of superseded requests, mapping transport/HTTP
  failure to a state.
- Input: `{tab: "all" | "following", refresh: boolean}`.
- Output: `{ok, status, payload, receivedAt}` — the **raw** payload, uninterpreted.
- Must not read domain fields. This confines the envelope asymmetry to one place.

### E.2 `FeedView` — normaliser / view model (`app.js`)

- Owns the only mapping from the three envelope variants (C.5) to one shape:
  `{items[], mode, queries[], filteredOut, windowDays, followedCount, followLimit,
  suggestedAuthors[], cooldownSeconds, cacheHours, refreshCooldownMinutes|null, source,
  disclaimer, usage|null, message|null, cached, stale, retrievedAt, errors{}}`.
- Rules: absent → `null`; never `0`, `[]`, or a default cooldown. `mode` for a following payload is
  `"following"` (a **client-assigned** value, laballed as such, not a server field).
- **PROPOSED:** keep it pure and synchronous so it is testable without a browser — this is the only
  unit of Phase 1 logic that should have real unit tests.

### E.3 `FeedState` — state machine (`app.js`)

Six mutually exclusive display states derived only from `FeedView` (matrix in H.1):
`loading → ready | empty | no-signal | broad-fallback | error | stale`.
Refreshing and cooldown are **orthogonal flags**, not states: one server response can carry data,
`cached: true` and `cooldown_seconds > 0` simultaneously (`homefeed.py:236-240`).

### E.4 `FeedRow` — presentational (`app.js`)

- Owns kicker, title link, author line with followed marker, venue/date, OA token, abstract
  disclosure, action row, provenance line.
- Input: one item, the current `follows[]` (for the marked-author check by `openalex_id`), and
  `mode`.
- Must not fetch, must not infer a match count (Section F, P4).

### E.5 `ContextRail` — right rail modules (`app.js`)

Five independent modules, each rendering only with real data:

| Module | Data | Availability |
|---|---|---|
| Your research terms | `queries` | `latest` only (`homefeed.py:289`) |
| Researchers to follow | `suggested_authors` | `latest` only (`:217`) — hide on Following |
| Followed researchers | `follows`, `followed_count`, `follow_limit` | both envelopes |
| Deadlines | **no field exists** | must not render at all |
| About this feed | `source`, `cache_hours`, `refresh_cooldown_minutes` (nullable), `filtered_out` (latest only), `disclaimer` | always renderable |

`HOMEPAGE_DESIGN_BRIEF.md:148` lists `upcoming_deadlines` as real data; **it is not in either
envelope**. That module is design aspiration, not a data source — it must be omitted, not faked.

### E.6 Shell and navigation (`index.html`, `app.js`, `style.css`)

- Owns rail, drawer, utility bar, page head, focus trap, route mapping.
- Route inventory from `HOMEPAGE_WIREFRAME.md:341-356` intersected with the real route table in
  Section D. Future items are disabled, not linked (`:221`, `:358`).
- **CONFIRMED defect to fix in the shell task:** filter tabs are anchors with a class toggle only —
  no `role="tab"`, `aria-selected` or `aria-current` (`UI_AUDIT.md:194`); and content swaps replace
  `#homeFeedArea` wholesale with no live region and no focus restoration
  (`UI_AUDIT.md:195`). Both are state-machine obligations, not polish (H.4).

**Boundary rule:** everything below `FeedView` receives view-model data only. Nothing below
`FeedView` may call `fetch`; nothing above `FeedSource` may know an envelope field name.

---

## F. API responsibility decisions

Stated as *reuse / normalise / add / reject*. Numbered `P1–P9` to avoid colliding with the
dependency steps `D0–D8` in Section G.

### P1 — REUSE: all existing endpoints; add none
Phase 1 needs no new route. Reads: `latest`, `following`, `list_follows`. Writes: `follow`,
`unfollow`, and the existing library-save path (pending C.8). **Rejected:** a `/api/feed/*` save
route, a feed search route, or a parallel `/api/home/*` namespace.

### P2 — NORMALISE IN THE CLIENT (recommended) — **PROPOSED**
Absorb the three envelope variants in `FeedView` (E.2). Zero backend change, zero migration, no
risk to the existing suite. Cost: the `null`-vs-empty discipline must be enforced at review, because
a single `|| 0` silently invents a fact.

### P3 — OPTIONAL SERVER-SIDE UNIFICATION — **PROPOSED, deferred**
Make `following` return the same keys as `latest` (`mode: "following"`, `queries: []`,
`filtered_out`, `suggested_authors: []`, `usage`, `refresh_cooldown_minutes`). Additive and
non-breaking, but it is a response-contract change: it **requires a test in the same commit**
(`AGENTS.md`) and must not change cache keys. **Recommendation: P2 now, P3 later.**

### P4 — REJECT: per-item "N of your terms matched"
`latest` merges per-query result sets (`homefeed.py:246-256`) and de-duplicates (`:274`) without
retaining which query produced which row; the payload has no per-item attribution (`:287-295`). The
design's `TOPIC MATCH · 2 of your terms` kicker (`HOMEPAGE_WIREFRAME.md:110`, `:180`) is therefore
**not implementable without reshaping the cached payload**.
**Phase 1 resolution:** the kicker is feed-level — `FOLLOWING` when an author is in `follows[]`,
`TOPIC MATCH` when `mode == "personalized"`, `BROAD RECENT` when `mode` is `broad` /
`broad-fallback`. No counts. If per-item attribution is ever wanted it needs a new cache-key
version so pre-existing cached payloads are not misread; that is not Phase 1.

### P5 — REJECT: server-side `type` / OA filtering
It would need new params, new cache keys and extra quota calls to return a subset of the same 20
rows. The design already filters the **loaded** set (`HOMEPAGE_WIREFRAME.md:125`). `open_access` is
confirmed (`openalex.py:73`) and `type` is read at `homefeed.py:148`, so client-side filtering is
safe. **Contract:** the count must read "`n` of 20 loaded", never a corpus-wide claim.

### P6 — REJECT: "Following" as a client-side filter of `latest`
The windows differ — 180 days (`homefeed.py:33`) versus 60/14 (`:31-32`) — and so do the cache keys
(`:230-231`, `:316-317`). Filtering the loaded `latest` set by author silently under-reports and
contradicts `HOMEPAGE_DESIGN_BRIEF.md:159-164`. **The Following tab switches data source.** Because
that spends a second OpenAlex quota call, it must load **lazily on first activation**, never on
first paint (`ARCHITECTURE.md:192-196`).

### P7 — REJECT: pagination in Phase 1
No offset/cursor exists in the service signatures (`homefeed.py:224`, `:301`) or routes.
`HOMEPAGE_DESIGN_BRIEF.md:139` and `UI_AUDIT.md:89` both say: label "20 recent works", omit "Load
more", never fake infinite scroll.

### P8 — REJECT: any new infrastructure
No table, no derived-terms store, no background job, no websocket, no client framework, no build
step. `AGENTS.md` forbids a Node build; `ARCHITECTURE.md:171-173` forbids native-binary
dependencies; `AGENTS.md` constraint 1 forbids paid services.

### P9 — REJECT: citation counts in the primary scan line
`citations_openalex` appears to exist (C.4, INHERITED). If shown at all, it may appear **only** in
the provenance line, labelled exactly "cited N times in OpenAlex", never in the title/venue scan
line (`HOMEPAGE_DESIGN_BRIEF.md:194`; `UI_AUDIT.md:99`). Owner may also choose to omit it (K14).

---

## G. Dependency order, file ownership and safe parallelism

### G.1 Blocking order

```
D0  Owner decisions K0-K15 (Section K)              — blocks all user-visible work
D1  This contract (T-102)                           — blocks implementation planning
D2  Envelope decision P2 vs P3                      — blocks D4 (view-model shape)
D3  Token + shell layer (style.css, index.html)     — app-wide blast radius (G.2)
D4  FeedSource + FeedView (app.js)                  — depends on D2
D5  FeedState + FeedRow (app.js)                    — depends on D4
D6  ContextRail (app.js)                            — depends on D4
D7  Responsive + drawer behaviour (style.css+app.js)— depends on D3, D5
D8  Verification: rendered viewports, keyboard,
    contrast, provenance audit                      — depends on D5-D7
```

D3 may run in parallel with D2 **only** because they touch disjoint files
(`style.css`/`index.html` vs `homefeed.py`/`app.py`). D4–D7 may **not** run in parallel with each
other.

### G.2 Same-file ownership and blast radius (hard constraints)

`research_hub/static/app.js` is a single ~4,077-line file carrying the feed, router, search, mail,
notifications, papers, literature tabs, forms, kanban, timeline, portfolio, ORCID, journal finder,
admin console, account and toasts (`ARCHITECTURE.md:51-57`; `UI_AUDIT.md:40`). `style.css` is
1,851+ lines holding three stacked token systems plus a late component layer
(`UI_AUDIT.md:84`, `:107`).

**Therefore:**
- **One** agent owns `app.js` for all of Phase 1. Two agents on it will collide, and the repo rule
  is "never run two agents on the same files simultaneously" (`AGENTS.md`).
- **One** agent owns `style.css` + `index.html`; those two are coupled (class names, shell
  structure) and are not safely split either.
- The only permissible parallel split is **{style.css, index.html} ‖ {homefeed.py, app.py}**, and
  only after D2 is frozen.
- No agent edits `research_home/**` and a design document in the same round.

**Blast radius the plan must budget for:** the token block is global. `DESIGN_SYSTEM.md:10.1`
instructs deleting the Atlas / research-index / Evidence-Desk palettes and defining tokens once,
and `DESIGN_SYSTEM.md:450` warns that the new tokens cascade and that auth, modal, table and form
surfaces must be audited afterwards, fixing only regressions the token change caused. So **D3 is an
app-wide change, not a homepage change.** Acceptance for D3 must include a non-home regression
check (login, modal, table, form), and D3 must not be scheduled in the same round as another UI
task.

**One resolved CSS conflict (not an owner decision):** `UI_AUDIT.md:67` says restore the de-boxed
layer and delete the later re-boxing block; `DESIGN_SYSTEM.md:449` says remove the duplicate
`.feed-*` rules at `style.css:631-718` and keep the final editorial layer. Both want **one** feed
CSS section but name different surviving ancestors. Implement against `UI_AUDIT.md:67` — delete the
re-boxing block, rewrite the de-boxed layer against the new tokens — because that finding survived
independent cross-review (`UI_AUDIT.md:9`, `:244`). Record the deletion in the commit message so the
choice is auditable.

### G.3 What is genuinely parallelisable

| Track | Files | May start |
|---|---|---|
| Backend contract (only if P3 approved) | `homefeed.py`, `app.py` feed block, one test file | after D1 |
| Token/shell track | `style.css`, `index.html` | after K2/K5/K8 decisions |
| Feed JS track | `app.js` | after D2 (P2/P3 frozen) |
| Verification track | no source edits; screenshots + axe + keyboard evidence | after D5–D7 |

---

## H. Honest states and provenance requirements

### H.1 State derivation matrix (authoritative for Phase 1)

| State | Derivation from the real payload | Required behaviour |
|---|---|---|
| **Loading** | request in flight | `aria-busy="true"` on the feed region, one visually hidden live message, static skeleton geometry, no shimmer (`HOMEPAGE_WIREFRAME.md:287`; `DESIGN_SYSTEM.md:333-337`). No spinner in a card. |
| **Ready (personalised)** | `mode == "personalized"`, items > 0 | Interest line from `queries`; count equals `items.length`. |
| **Ready (broad)** | `mode == "broad"`, items > 0 | No-signal sentence (`HOMEPAGE_DESIGN_BRIEF.md:97`). Never print "Based on:" with an empty list. |
| **Broad fallback** | `mode == "broad-fallback"` (`homefeed.py:258-261`) | **Not defined in any design document.** Copy must say the terms matched nothing and a broad recent feed is shown. Must not reuse "no research terms yet" — the user *has* terms. |
| **Empty** | items == 0, no errors | "No recent works to show". If `filtered_out > 0`, say records were returned but failed validation; else say the provider returned nothing for this window (`HOMEPAGE_DESIGN_BRIEF.md:198`). |
| **No signal** | `mode == "broad"`, items == 0, no errors | Broad-feed sentence + one real path to add a paper or save a source. |
| **Following, no follows** | `followed_count == 0` | Render server `message` (`homefeed.py:311`) verbatim; do not invent a count. |
| **Following, follows but no works** | `followed_count > 0`, items == 0 | Server `message` (`:365-366`). |
| **Error (no cache)** | `errors` non-empty, items == 0, `stale == false` | Provider named from `source`/`errors` key; "nothing is simulated"; retry. |
| **Stale** | `stale == true` (`:283-285`, `:342-344`) | "Last cached results" + payload `retrieved_at`; **only reachable inside the 6 h TTL** (C.6). |
| **Refreshing / cooldown** | `cached == true` **and** `cooldown_seconds > 0` | Show remaining cooldown, state that data is cached. **Never** show "refreshed" (`:236-240`). |
| **Unknown field** | key absent → `null` in `FeedView` | Render nothing. No default that implies a fact. |

### H.2 Provenance requirements per row

1. **Source** — `OpenAlex`, from `source` (`homefeed.py:218`). Never "Crossref", never "verified".
2. **DOI** — the item's `doi` (`openalex.py:64`) as a `doi.org` link; if empty, no DOI. Never
   construct one.
3. **Retrieval time** — the item's own `retrieved_at` (`homefeed.py:281`), not page-load time.
4. **Open access** — text token from the boolean `open_access` (`openalex.py:73`). Never
   "peer-reviewed", never "Q1" (`HOMEPAGE_DESIGN_BRIEF.md:195`).
5. **Type** — `article`/`review` from `type` (`homefeed.py:148`), title-cased, not a badge.
6. **Author identity** — OpenAlex-derived and unverified; the disclaimer (`homefeed.py:38-42`) must
   be reachable from "About this feed" (`HOMEPAGE_DESIGN_BRIEF.md:196-197`).
7. **Feed-level caveats** — `cache_hours`, `refresh_cooldown_minutes` (**when present**),
   `filtered_out` as "`n` records did not pass validation", and the disclaimer.
8. **Quota** — `usage` exists only on `latest` (`:219`); show it there or omit it. Never estimate.
9. **Citation count** — provenance line only, exact label, or omitted (P9/K14).
10. **Provenance is not decoration** — `DESIGN_SYSTEM.md:19` makes it a per-row requirement; a row
    without a source, DOI-present-or-absent and retrieval date is incomplete, not "clean".

### H.3 Copy rules that must not break

- An empty feed never says "you're all caught up" (implies completeness the provider cannot
  guarantee) and never shows a zero-metric tile.
- A validation drop (`filtered_out`) is not a hidden count and not an error.
- "Latest" means provider-indexed, never exhaustive or real-time (`ARCHITECTURE.md:197-202`).
- No `Soon` item is a link (`HOMEPAGE_WIREFRAME.md:221`).
- The `RETRACTED` state (`DESIGN_SYSTEM.md:307`) is unreachable in normal content because retracted
  works are filtered (`homefeed.py:146-147`). Do not build UI for it; document why.
- Dates: `9 Dec 2026` for publication, `9 Dec 2026, 14:05` for retrieval (`DESIGN_SYSTEM.md:423`).

### H.4 Accessibility obligations attached to the state machine

These are confirmed current defects (`UI_AUDIT.md:194-195`) that Phase 1 must close, because they
are the mechanism by which the honest states are perceivable:

- Filter tabs need tab semantics: `role="tablist"`/`role="tab"`, `aria-selected`, and roving focus —
  or an explicitly documented alternative. A class toggle is not a selected state.
- Every feed content swap (tab change, refresh, error, empty) must announce via
  `role="status"`/`aria-live="polite"` and restore focus sensibly.
- The 768 px breakpoint currently places the context rail **after** the entire feed
  (`UI_AUDIT.md:177`), so context is effectively unreachable; the design requires a disclosure
  *above* the feed (`HOMEPAGE_WIREFRAME.md:167-169`). This is a responsive acceptance criterion, not
  a preference.

---

## I. Privacy and trust boundaries

1. **Feed content is public metadata only.** Items are OpenAlex records (`homefeed.py:3-8`). No
   manuscript, document text or private collaboration data may enter the feed payload
   (`HOMEPAGE_DESIGN_BRIEF.md:42`, `:186`; `ARCHITECTURE.md:187-191`).
2. **Follows are private and per-user.** Every query is scoped by `user_id`
   (`homefeed.py:390-392`, `:432`); there are no follower-count tables (`ARCHITECTURE.md:114-117`).
3. **Derived interest terms leave the machine.** `queries` are built from the user's own paper
   keywords and library text (`homefeed.py:116-140`) and sent to OpenAlex as `search`
   (`:248-252`). This is how the feed works, but it is **broader than**
   `ARCHITECTURE.md:189-190` ("only a user-typed search phrase … leaves the machine") and
   `AGENTS.md` constraint 5, both of which predate Phase 4c. **Phase 1 must not widen it:** no full
   titles, abstracts, document text or unpublished author names in outbound queries. Needs explicit
   owner acknowledgement (K7) because displaying the terms makes the behaviour visible for the
   first time.
4. **Client-side filtering is never a privacy control** (`HOMEPAGE_DESIGN_BRIEF.md:42`). Absence of
   private data is enforced by the payload, not by hiding rows.
5. **No new write path may bypass CSRF or user scoping.** Any new POST (there should be none) needs
   the double-submit token and server-side `user_id` filtering (`AGENTS.md`;
   `ARCHITECTURE.md:178-183`).
6. **No new outbound hosts.** No provider, font CDN or analytics (`HOMEPAGE_DESIGN_BRIEF.md:238`;
   `AGENTS.md` constraint 1).

---

## J. Rejected designs (explicit)

| Rejected | Why |
|---|---|
| A new feed endpoint or `/api/feed/save` | Duplicates an existing contract; the save path is already under verification (C.8). |
| Server-side facet filtering for All/Following/OA/Reviews | Extra quota calls and cache keys for a subset of 20 loaded rows. |
| Per-item "matched N terms" | Not derivable; needs a reshaped cached payload and a cache-key version. |
| Client-side "Following" filtering of `latest` | Windows differ (180 vs 60/14 days); under-reports and contradicts the brief. |
| "Load more" / infinite scroll | No cursor exists; faking it is explicitly forbidden. |
| A recommendation model or score badge | Out of scope, unfalsifiable, implies a verdict (`AGENTS.md` honesty rule). |
| React/Vue/build step | `AGENTS.md` has no Node build; `HOMEPAGE_DESIGN_BRIEF.md:206` non-goal. |
| Eager fetch of both feeds on first paint | Doubles OpenAlex quota use per visit (`ARCHITECTURE.md:192-196`). |
| New SQLite table for terms/filters | Nothing to persist; terms are derived deterministically. |
| Rendering the design's example DOI/author/venue | Fabricated data (`HOMEPAGE_WIREFRAME.md:335`). |
| Building a `RETRACTED` row state | Retracted works are filtered before display (`homefeed.py:146-147`). |
| A dead `Add to project` primary button | Must be disabled with a stated Phase 3 reason or omitted (`HOMEPAGE_DESIGN_BRIEF.md:128`). |

---

## K. Unresolved owner decisions

| # | Decision | Blocks | Recommendation |
|---|---|---|---|
| K0 | **What does "Phase 1" mean?** The documents disagree: brief §5 puts frontend in "Phase 2" (`HOMEPAGE_DESIGN_BRIEF.md:159`), `UI_AUDIT.md` says "verify in Phase 1", `DESIGN_SYSTEM.md:5` is "awaiting approval before Phase 1 high-fidelity work" and its §10 is "Implementation notes for Phase 2". | Every acceptance criterion and the whole D3–D8 plan | Define "Phase 1 = design system + shell + feed implementation in the current SPA", and re-label the design docs to one numbering. Without this, "Phase 1 complete" is untestable. |
| K1 | Product wordmark/name (design uses "Research Platform" placeholder) | Shell, `index.html` title/meta, all copy | Neutral placeholder; HAXNO is parent company, not product brand (`HOMEPAGE_DESIGN_BRIEF.md:228`; `UI_AUDIT.md:7`, `:223`). |
| K2 | Navigation model: visible disabled "Coming next" group vs hidden future items | Rail, drawer, route table | Visible disabled group with `aria-disabled` (`HOMEPAGE_WIREFRAME.md:358`; `DESIGN_SYSTEM.md:231`). |
| K3 | Remove the workspace KPI strip from Home | Right rail composition | Remove (`HOMEPAGE_DESIGN_BRIEF.md:151`; `UI_AUDIT.md:96`). |
| K4 | Lead "top match" row vs all rows equal | Row rhythm, CSS | All rows equal until match quality is proven (`HOMEPAGE_DESIGN_BRIEF.md:252`). |
| K5 | Dark mode maintained or deferred | Token layer (D3) and every new component | Maintain — it exists (`ARCHITECTURE.md:48-50`; `DESIGN_SYSTEM.md:67-89`); deferring creates a visible half-theme (`UI_AUDIT.md:214`). |
| K6 | Confirm the vanilla SPA for Phase 1/2 | Entire architecture | Confirm (`HOMEPAGE_DESIGN_BRIEF.md:250`); no build step exists. Note `UI_AUDIT.md:45`: the owner *prefers* React — this needs a real answer, not an assumption. |
| K7 | Acknowledge that derived interest terms are transmitted to OpenAlex | Privacy sign-off, interest line | Acknowledge and document; freeze scope to short derived phrases (I.3). |
| K8 | Command Center + HAXNO in the shell | Shell, `index.html` | Remove both from the user-facing product. Keep the Command Center as a separate local service; it is a loopback dev link, dead on a deployed host (`UI_AUDIT.md:90`, `:245`), and `ARCHITECTURE.md:176-177` does not require a Hub→CC nav item. |
| K9 | Normalised `following` envelope now (P3), or client-normalise (P2)? | D4 start | P2 in Phase 1; revisit P3 with tests later. |
| K10 | Is `broad-fallback` a distinct user-visible state? | Copy deck, empty-state component | Yes — it is the only honest way to say "your terms found nothing". |
| K11 | Label confirmations: "Publishing" for `#/papers`, "Research Profile" for `#/portfolio`, "Research Intelligence" scope | Rail labels | Do not rename until scope is agreed (`HOMEPAGE_WIREFRAME.md:346-350`, `:381-383`). |
| K12 | Mobile context: bottom sheet vs separate route | Responsive behaviour D7 | Bottom sheet (`HOMEPAGE_WIREFRAME.md:369`), pending owner acceptance (`:386`). |
| K13 | **Resolve the Save endpoint conflict (C.8) before wiring Save** | Feed row actions, D5 | Treat as a verification task: read `app.js` around the save handler and the `app.py` library route, record the real path, then implement. Do not choose between two contradictory documents. |
| K14 | Ship `citations_openalex` at all? | Row provenance line | Omit in Phase 1. If kept: provenance line only, exact label, never the scan line (`HOMEPAGE_DESIGN_BRIEF.md:194`; `UI_AUDIT.md:99`). |
| K15 | Accept the "Reading Room" palette + serif pairing (`DESIGN_SYSTEM.md:458-466`) | D3 cannot start without it | Accept the palette and type pairing; it is contrast-checked (`DESIGN_SYSTEM.md:9`, `:31-58`). |

---

## L. Verification plan for downstream tasks (no code here)

1. **Envelope fixtures:** build fixtures from the three real variants (`homefeed.py:207-221`,
   `:352-367`, `:304-312`) and unit-test `FeedView` for `null`-not-zero on every missing key.
2. **State coverage:** one reachable fixture per H.1 row; `broad-fallback`, cooldown-refresh and
   stale-inside-TTL are the three most likely to be skipped.
3. **Provenance audit:** assert no DOI, author, venue or count in the DOM that is absent from the
   fixture payload. This is a mechanical check, not a review opinion.
4. **Rendered evidence:** 1440/1024/768/360 screenshots plus keyboard-only walkthrough, focus
   visibility, drawer trap/`Esc`, 44 px primary targets, AA contrast. Ships as artifacts; source
   reading is not a substitute (`UI_AUDIT.md:15`, `:29`).
5. **Non-home regression (D3):** login, modal, table and form surfaces after the token swap
   (`DESIGN_SYSTEM.md:450`).
6. **Privacy check:** no document text, manuscript title beyond short derived terms, or private
   collaboration data in any request or payload.
7. **Full suite:** `./.venv/Scripts/python.exe -m pytest -q`; report the real count, never an
   assumed one.

---

## M. Limitations of this document

- `PROJECT_STATUS.md` was not read (read budget exhausted); no claim here depends on it, but a
  status-level conflict with it would not have been detected.
- The Save endpoint is **unresolved** (C.8); the two available sources contradict each other.
- `citations_openalex`, `url`, `oa_id` and `publication_date` are INHERITED from `UI_AUDIT.md:153`,
  not re-read in `openalex.py`.
- Exact URL path strings and the GET/POST+CSRF split are INHERITED.
- The stale-cache limitation is scoped to `latest`/`following` as read; `_cache_get_any` call sites
  elsewhere were not searched.
- All visual claims are code-derived; no rendering was performed (no browser, no server start).
- No tests were run and no validator was executed by this agent.

---

# Handoff report

## 1. Task ID

T-102 — Phase 1 component and API contract boundaries (retry attempt 2).

## 2. Work completed

Authored `.handoff/agents/product-architect/T-102.md`: a Phase 1 contract covering feed data
sources, five component boundaries, API reuse/normalise/reject decisions (`P1–P9`), dependency order
and same-file ownership constraints (`D0–D8`), a twelve-state honest-state matrix, provenance rules,
privacy boundaries, rejected designs, and sixteen numbered owner decisions (`K0–K15`). No
application code, schema, design document or configuration was edited.

## 3. Files inspected

- `.handoff/tasks/T-102.json`
- `.handoff/failures/T-102-session-summary.md`
- `AGENTS.md`
- `ARCHITECTURE.md`
- `docs/design/research-home/HOMEPAGE_DESIGN_BRIEF.md`
- `docs/design/research-home/HOMEPAGE_WIREFRAME.md`
- `docs/design/research-home/DESIGN_SYSTEM.md`
- `docs/design/research-home/UI_AUDIT.md`
- `research_hub/homefeed.py`
- `research_hub/sources/openalex.py` (targeted grep: field selection and normalisation)
- `research_hub/app.py` (targeted grep: feed route call sites)

Not read: `PROJECT_STATUS.md` (read-budget limit). Restricted paths were not opened: `.env*`,
`data/documents/**`, `data/*.db`.

## 4. Files changed

- `.handoff/agents/product-architect/T-102.md` (created).

No other file was written or modified.

## 5. Decisions made

- Feed item fields are frozen to what the backend supplies; the only "new" values are client-assigned
  labels (e.g. `mode: "following"`), explicitly flagged as client-side.
- Client-side envelope normalisation (P2) recommended for Phase 1; server-side unification (P3)
  additive and deferred.
- "Following" switches endpoints rather than filtering `latest` (180 vs 60/14-day windows).
- Per-item match counts (P4), server-side facets (P5), pagination (P7), a feed-specific save route
  (P1), a build step and any new infrastructure (P8) are rejected with reasons.
- The token layer (D3) is treated as an **app-wide** change with a mandatory non-home regression
  check, not a homepage-local change.
- `app.js` (≈4,077 lines) and `style.css`+`index.html` are each single-owner for the phase.
- The Save endpoint is recorded as an unresolved evidence conflict (C.8/K13), not silently chosen.
- A phase-numbering conflict across the three design documents is raised as the blocking decision K0.

## 6. Tests executed

None. The task contract disables shell for this subagent and states the orchestrator will run
`python scripts/agent_handoff.py check-report --task-id T-102 --report .handoff/agents/product-architect/T-102.md`.
No pytest run, no browser run, no validator run.

## 7. Actual test results

Not applicable — no test or validator was executed by this agent, so no pass/fail result is claimed.
Architecture claims were checked at the cited `file:line`; claims not re-read are labelled INHERITED
or listed as limitations.

## 8. Limitations

- `PROJECT_STATUS.md` was not read (read budget).
- The Save endpoint is unresolved: `failures/T-102-session-summary.md:21` says
  `POST /api/lit/library`; `UI_AUDIT.md:136` says `/api/feed/save`.
- `citations_openalex` / `url` / `oa_id` / `publication_date` are inherited from `UI_AUDIT.md:153`.
- Exact URL strings and the CSRF method split are inherited, not re-read.
- The stale-cache finding is scoped to `latest`/`following` as read.
- No rendering evidence exists for this document; all visual statements are code-derived.
- This is a proposal. It is not approved and cannot approve itself.

## 9. Dependencies

- K0, K1, K2, K5, K6, K7, K9 and K13 are on the critical path before D3/D4 can start.
- A separate backend task only if P3 is approved; otherwise no backend work is required.
- One implementation task for `style.css`+`index.html`, one for `app.js`, sequenced per G.1.
- A verification task for rendered viewports, keyboard, contrast, provenance and the non-home token
  regression.

## 10. Recommended next action

Send this contract to review (Freebuff) for evidence and constraint checks. Resolve K0 (phase
numbering) and K13 (Save endpoint) first — both are cheap, and both currently block unambiguous
implementation. Then put K1/K2/K5/K6/K7/K9/K15 to the owner, and only on approval open the
token/shell task (D3) and, after the envelope decision is frozen, the single-owner `app.js` task (D4).
