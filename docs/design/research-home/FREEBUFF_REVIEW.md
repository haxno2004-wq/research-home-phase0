# Independent Review — Freebuff, consolidated

**Phase:** 0
**Reviewer:** Freebuff (independent UI/UX and research-product review)
**Delegated by:** OpenCode via `scripts/freebuff_driver.py`
**Worktree:** `D:\OPEN\research-home-freebuff` (branch `research-home-freebuff-audit`, base `03287d2`)
**Artifact:** `.handoff/FREEBUFF_REVIEW.md` — 414 lines, 25,666 bytes, SHA-256 `173122524B0CD855E4AD278D2420D80611125D36AD8FB89CE13043F9B2957B57`
**Preserved copy:** `docs/design/research-home/evidence/FREEBUFF_REVIEW_2026-12-09.md`
**Status:** review completed; accepted as an independent cross-check after line-level verification. Not rendered evidence.

---

## 1. Delegation record

Two runs were attempted. Neither is presented as more successful than it was.

| Run | Brief | Outcome |
|---|---|---|
| 1 | Full Phase 0 brief (`FREEBUFF_PHASE0_TASK.md`) | Failed after ~11 minutes with `Agent run error: Freebuff could not confirm that the provider finished its response after several retries. Last error: A connection-level error occurred while requesting or reading the provider response.` It wrote no review file; `git status` stayed clean. |
| 2 | Reduced read scope, <500-line deliverable (`FREEBUFF_PHASE0_TASK_SHORT.md`) | Wrote `.handoff/FREEBUFF_REVIEW.md` at 17:16:42, then the CLI ended at 17:16:45 with `Your session ended before this request started. Send your message again to start a new one.` The file was already complete, including its own Handoff section. No screenshots were produced (`freebuff-shots/` is empty). |

No application code, tests, data or docs were modified by Freebuff. `.handoff/` is git-ignored, which is why `git status` is clean despite the written file. The artifact was copied into the Phase 0 docs with its hash recorded above.

**Consequence:** there was no opportunity for follow-up questions or a second-pass review. The document is a single, complete pass.

---

## 2. Verdict

Freebuff’s verdict: **partly credible, not yet a professional academic product.** The honesty engineering is genuinely strong — real OpenAlex works, validated dates, no fabricated rows, explicit “nothing is simulated” errors — but the surface undermines it. The single biggest gap is that there is no composed reading surface: **the cascade says “SaaS card grid”, and the cascade wins.**

That verdict is accepted. It matches the corrected OpenCode audit, and its decisive claim was verified directly (see §3).

---

## 3. The decisive finding, verified

Freebuff found that a later stylesheet block overrides the editorial feed:

- `style.css:1032-1044` de-boxes `.feed-item`: transparent background, no border, top hairline only, zero radius, no shadow.
- `style.css:1550-1554` then re-declares `.feed-item, .lit-item` with `background:var(--panel)`, a 1 px border, a 3 px left brand spine, `border-radius:9px`, `box-shadow:var(--shadow)`, and a hover transform with a stronger shadow.

Same specificity, later in the file: **the card wins.** Direct re-reading confirmed it, and `.feed-item` has no later base override (only a print shadow reset and a mobile padding rule). The OpenCode audit had treated the de-boxed layer as the live result; that was wrong and has been corrected in `UI_AUDIT.md`.

The same pattern affects the rail: `style.css:1035-1036` de-boxes `.rail-card`, then `style.css:1567-1569` re-cards it with panel, border, 9 px radius and shadow. `.home-grid` is declared nine times with four desktop rail widths (320/300/308/286 px), so the final layout is 308 px at ≥1200 and 286 px at 1041-1200.

---

## 4. Findings accepted

| # | Finding | Verification |
|---|---|---|
| 1 | **Live feed is boxed, not editorial** (`style.css:1550-1554`) | Verified; corrected throughout the audit. |
| 2 | **Developer topology exposed**: account menu links to `http://127.0.0.1:8501` as “Command Center” (`index.html:105-106`) | Verified; added as audit P0-7. |
| 3 | **Required actions missing**: no Cite, no labelled Open, no Add to project (`app.js:664-670`) | Verified; already audit P0-2. |
| 4 | **Tabs have no tab semantics; content swaps are silent** (`app.js:842-855`, `1015-1017`) | Verified; added to audit §9. |
| 5 | **Operations prose precedes the literature**: two status paragraphs per feed, repeated provenance per row, quota in the rail (`app.js:720-723`, `765-768`, `816-824`; `style.css:1565`) | Verified; matches audit P1-4/P1-5. |
| 6 | **Font and pill drift**: Constantia at `1053` vs `var(--font-reading)` (Cambria) at `1556-1557`; type/OA pills at `676-681` only partly de-pilled at `1017-1021` | Verified; matches audit P1-3. |
| 7 | **Rail is always four carded modules**, mounted on both tabs and stacked after the feed below 1040 px (`app.js:776-825`, `1029`; `style.css:1567-1569`, `1733-1735`) | Verified; audit P1-1 strengthened. |
| 8 | **“For You” is not the page identity**; three names for the page, no section heading or count (`app.js:1006-1018`; `index.html:118`, `132`) | Verified; already audit P0-5. |
| 9 | **Server-side per-user scoping was not inspected** by Freebuff; privacy claims cover the DOM only | Accurate limitation; the backend review remains separate. |

---

## 5. Where the reviews agree

- Visible HAXNO product branding must go.
- The publication action set is incomplete.
- Navigation does not match the product map; future items need an honest model.
- The KPI rail weakens the feed-first requirement.
- Status copy is operational rather than editorial.
- The feed’s honesty, filtering, stale-cache handling, escaping and private follows are real strengths to preserve.
- The homepage needs a warm editorial direction, not a dashboard skin.

## 6. Where the reviews differ, and how it was resolved

| Freebuff proposal | Resolution |
|---|---|
| Palette `#F4F0E6` / `#A8452A` / `#0E5A62` etc. | **Not adopted.** Freebuff explicitly did not measure contrast. The Reading Room palette in `DESIGN_SYSTEM.md` is measured (AA except copper at 4.35 for large text/rules only). |
| Numbered header `02 — For You`, 96 px metadata gutter | **Not adopted.** It adds a newspaper-pastiche structure the brief did not ask for, and `frontend-design` flags this cluster as a generated-design tell (`SKILLS_AUDIT.md` §7). The wireframe keeps a simpler page head and a single kicker. |
| “No Open action until an in-app record page exists” | **Qualified.** No record page exists, so the honest interim action is a labelled `Open at publisher ↗`; removing Open would hide a real capability. |
| Rail capped at two modules | **Directionally accepted, scope adjusted.** Only modules with real data, ordered by value, no KPI strip, no cards. The brief’s longer inventory is allowed when each module is genuinely populated. |
| Citation counts removed from the feed | **Deferred to Phase 1.** Keep real values but move them off the primary scan line and label them as OpenAlex counts, not impact. |

## 7. Reference corrections

Freebuff’s substance held, but several line references drifted. These were corrected before anything was attributed to it:

| Claimed | Actual |
|---|---|
| sr-only `<h1>` at `index.html:157` | `index.html:132`; the file has 147 lines |
| Stale-cache copy at `app.js:716-724` | `app.js:704-706`; `716-724` is the empty state |
| Privacy copy at `app.js:620-635` | `app.js:736-740` and `803-804`; `620-635` is the author chip |
| Row provenance at `app.js:661` | `app.js:665` |
| `.feed-item` at `style.css:1549-1551` | `style.css:1550-1554` |
| `.feed-title` at `style.css:1552` | `style.css:1556-1557` |
| `.home-grid` “four times” | Nine declarations at `633, 636, 1033, 1146, 1194, 1548, 1720, 1733, 1772` |

These are 2-8 line drifts plus two material misreferences. They do not change the findings, but they confirm the review was code-read rather than rendered.

## 8. Corrections applied to the Phase 0 pack

- `UI_AUDIT.md`: cross-review note; current-home anatomy; “what works” item 1; P0-1; new P0-7; P1-1; P1-12; responsive table; accessibility items 8-9; reusable assets; verdict; new §13 cross-review record.
- `DESIGN_SYSTEM.md`: opening now says the de-boxed intent is currently overridden, not live.
- `HOMEPAGE_DESIGN_BRIEF.md`, `HOMEPAGE_WIREFRAME.md`: unchanged; they describe the target, not the current render.
- `SKILLS_AUDIT.md`: only its Freebuff status line was updated to record the final run outcome; its findings and proposals are unchanged.

## 9. Limitations

Freebuff stated, and this consolidation preserves, the following limits:

- The app was **not rendered**; no browser, no screenshots. All visual claims are from CSS/markup.
- Cascade order was inferred from file order; specificity conflicts beyond equal-specificity file order were not exhaustively computed. The decisive equal-specificity claim was manually verified.
- Dark theme was outside its read range; token completeness is unverified.
- Server-side authorisation of `/api/summary`, `/api/feed` and `/api/feed/following` was not inspected.
- Contrast ratios in its proposed palette were targets, not measurements.
- The CLI session ended immediately after writing, so no follow-up was possible.

**Conclusion:** the Freebuff review is a useful independent corroboration and caught a genuine P0 that the OpenCode audit missed. It is not a rendered audit, a security review or a test report, and it is not treated as one.
