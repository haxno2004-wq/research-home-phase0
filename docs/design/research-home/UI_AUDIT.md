# UI Audit — Research Home Feed

**Phase:** 0 (audit only)
**Worktree:** `D:\OPEN\research-home-phase0` (branch `research-home-phase0`, base `03287d2`)
**Auditor:** OpenCode
**Date:** 2026-12-09
**Product name:** not final. This document uses “Research Platform” as the working label; HAXNO is treated as the parent company, not the product brand.

**Cross-review correction (2026-12-09):** Freebuff’s independent audit found, and direct re-reading confirmed, that the de-boxed feed rules at `style.css:1032-1071` do **not** win the cascade. A later block at `style.css:1548-1554` re-boxes `.feed-item` with a panel, 9 px radius, shadow, left brand spine and hover lift. The live homepage therefore renders rounded cards, not editorial rows. This audit and its responsive table were corrected accordingly. Line references in the Freebuff review were spot-checked; see §13 for what was accepted, corrected or rejected.

---

## 1. Scope and evidence

This is a code-and-contract audit of the live Research Hub interface in `research_hub/static/`, plus the existing v2 prototype and prior review. It is **not** a rendered browser audit. The worktree has no `.venv` and no `data/research_hub.db`, so the app was not started here. Findings that depend on a live render are marked **verify in Phase 1**.

Evidence base:

| Evidence | What it establishes |
|---|---|
| `research_hub/static/index.html` | Shell, masthead, navigation, search, route container |
| `research_hub/static/app.js` | Routes, home feed state, cards, rail, follows, save, honest disabled features |
| `research_hub/static/style.css` | Three stacked token layers plus a late component layer that re-boxes the feed and rail; responsive rules |
| `research_hub/homefeed.py` | Feed contract, personalisation, privacy, caching, quotas |
| `design/freebuff-ui/DESIGN_V2.md` + `prototype/` | Reference direction only; not the live app |
| `.handoff/FREEBUFF_REVIEW.md` (freebuff worktree) | Independent audit used as a cross-check; claims were verified line by line before acceptance |
| `AGENTS.md`, `HANDOFF.md` | Project rules, current state, known limitations |

Not inspected: browser-rendered screenshots of the live app, screen-reader output, or real OpenAlex responses from this worktree. The v2 prototype screenshots from the earlier review pack are reference material, not evidence of the live app.

The prior Freebuff prototype review is **not present in this repository** — `docs/design/` contains `DESIGN_DIRECTIONS.md` and the UI lab assets only. That review exists in the external handoff pack and is not used as code evidence here.

---

## 2. Actual architecture

The current product is **FastAPI + a vanilla-JS single-page app**, not React.

- Backend: `research_hub/` (Python), `requirements.txt` (FastAPI, Uvicorn, pytest, pypdf, httpx).
- Frontend: three static files — `index.html` (147 lines), `app.js` (4,077 lines), `style.css` (1,851+ lines).
- Data: SQLite through `research_hub/db.py`; feed metadata from OpenAlex; private follows stored per user.
- Routing: hash routes defined at `app.js:3982-4000` — `home`, `portfolio`, `papers`, `submissions`, `documents`, `literature`, `similarity`, `journals`, `settings`, `admin`.
- Visual system: no framework, no web fonts, no build step. CSS custom properties with a light/dark theme.

**Constraint:** The owner prefers React/TypeScript/Vite/Tailwind, but the working app is a no-build vanilla SPA. Replacing it is a Phase 1+ architecture decision requiring explicit approval. Phase 0 assumes the existing stack is retained for the homepage work.

---

## 3. Current home anatomy

| Region | Current implementation | Notes |
|---|---|---|
| Masthead | `index.html:15-112` | Sticky, 68 px (`style.css:1292`), brand + global search + add paper + notifications + messages + theme + settings + profile |
| Left navigation | `index.html:114-129`, `style.css:1428-1450` | 252 px tide rail; 6 items; 44 px rows; 3 px copper active bar |
| Page head | `app.js:1006-1018` | “Your research workspace” + description + “Discover literature” + “Refresh feed” |
| Tabs | `app.js:1015-1018` | “Recent works” / “Following” |
| Main grid | `app.js:1019-1022`, `style.css:1548`, `1720`, `1733` | `1fr + 308 px` at ≥1200; 286 px at 1041-1200; single column at ≤1040 |
| Feed | `app.js:635-672`; `style.css:1032-1071` (de-boxed intent), `1550-1554` (winning block) | **Re-boxed in the live cascade:** panel background, 1 px border, 3 px brand spine, 9 px radius, shadow and hover lift; serif title at 21 px |
| Right rail | `app.js:776-825`; `style.css:1567-1569` | Four card modules: workspace KPIs, upcoming deadlines, researchers to follow, source/quota note |

The live page is **not** an editorial index yet. The de-boxing rules at `style.css:1032-1071` are overridden by `style.css:1548-1554`, so the feed renders as rounded, shadowed cards with a left brand spine and a hover lift; the rail is carded at `style.css:1567-1569` as well. The *intent* of the de-boxed layer is the strongest existing design decision and should be restored — but it is currently dead code, not the rendered result.

---

## 4. What works (keep)

1. **The feed’s de-boxed intent is right, but it loses the cascade.** `style.css:1032-1044` removes panel backgrounds, borders, radius and shadow from `.feed-item`, leaving a top hairline and generous padding. Then `style.css:1548-1554` re-declares a panel, 9 px radius, shadow, left brand spine and hover lift, so the rendered result is a card grid. Phase 1 should restore the de-boxed layer and delete the later block — not append a third override.
2. **Publication hierarchy is broadly correct.** Type and open-access status sit above the title (`app.js:647-652`); title is the strongest element (`app.js:654-656`); authors follow (`app.js:657`); abstract is a disclosure (`app.js:658-659`); DOI and save are in a separated footer (`app.js:664-670`).
3. **Honesty is designed in, not bolted on.** The feed states its source, cache age, refresh cooldown and coverage limits (`app.js:675-698`), and errors say “nothing is simulated” (`app.js:703-706`). Retracted, future-dated and non-article/review records are filtered (`homefeed.py:143-158`).
4. **Privacy is real.** Follows are scoped to `user_id` in SQLite (`homefeed.py:387-394`, `397-424`); there are no public follower counts, likes or comments. The UI explains this (`app.js:736-740`, `803-804`).
5. **Disabled social features are honest.** Notifications and messages open explanatory panels that refuse to invent counts (`app.js:197-240`); both buttons are hidden under 900 px (`style.css:1177`).
6. **Global search is a real action.** It validates two characters, hands the phrase to Literature → Discover, and runs a real Crossref/OpenAlex query (`app.js:183-195`).
7. **Basic accessibility is present.** Skip link (`index.html:13`, `style.css:67-70`), visible focus rings (`style.css:1484-1485`), `aria-current` on active nav (`app.js:4015-4019`), `aria-busy` on route transitions (`app.js:4035`, `4053-4055`), reduced-motion handling (`style.css:1838`).
8. **The warm academic palette already exists in the file but is dead.** `style.css:1-20` defines parchment `#F3EBDD`, navy `#173A5E` and copper `#B5653A`; later layers override it. The owner’s requested direction is therefore a restoration and refinement, not an alien import.

---

## 5. Prioritised findings

### P0 — blocks the Phase 1 design or violates an explicit requirement

| # | Finding | Evidence | Why it matters | Recommendation |
|---|---|---|---|---|
| P0-1 | **Three token systems plus a late component layer are stacked in one stylesheet.** Atlas (warm), “research index” (cool chalk/pine), and Evidence Desk (mineral white/teal) all define `:root` tokens; later layers override earlier ones, and `style.css:1548-1573` re-boxes the feed and rail after the editorial layer has de-boxed them. | `style.css:1-20`; `style.css:838-858`; `style.css:1247-1295`; `style.css:1548-1573`; 7 root/theme blocks total | The live look is cool mineral white with rounded, shadowed cards — not the requested warm editorial index. Every new rule risks winning or losing by cascade accident. | Phase 1 replaces the token layers with **one** block and the component layers with **one** block per component. Treat the warm Atlas palette as the ancestor, Evidence Desk’s teal/copper roles as the semantic base, and delete dead overrides rather than appending another. |
| P0-2 | **Required publication actions are missing.** Cards expose DOI and “Save to library” only. There is no **Cite**, no explicit **Open publication**, and no **Add to project**. | `app.js:664-670` | The brief requires all four actions where supported. A title link is not a labelled action. | Add a footer action row: `Open` (external), `Cite` (modal + copy), `Save`/`Saved`, `Add to project` (project picker). Until the project model exists, render `Add to project` as unavailable with a reason, not a dead button. |
| P0-3 | **Navigation does not match the product map.** Current nav: Research home, Portfolio, Papers & submissions, Documents, Journal finder, Literature & integrity. Missing: Discover, My Library, My Projects, Collaborations, Manuscript Studio, Research Intelligence, Publishing, Research Profile, Settings. | `index.html:118-123` vs the brief | Adding eight dead links would violate “every visible action must work or be explicitly unavailable”. Hiding them makes the product feel smaller than it is. | Adopt a two-tier nav: **Workspace** (working surfaces) and **Coming next** (disabled items with a visible “Soon” tag and `aria-disabled`). Map Portfolio → Research Profile, Literature → Discover, Papers → Publishing/Manuscript Studio only where the destination is real. Settings moves from the masthead-only icon into the nav foot. |
| P0-4 | **Visible HAXNO product branding remains.** Title, meta description, wordmark and page titles use HAXNO. | `index.html:6`, `index.html:8`, `index.html:30`; `app.js:4032` | The owner explicitly excluded HAXNO as the visible product name. | Use a neutral wordmark and `Research Platform` placeholder in the implementation branch; keep HAXNO only in parent-company/legal copy. Naming is an owner decision. |
| P0-5 | **“For You” is not the page’s identity.** The page is “Your research workspace”, with tabs “Recent works” / “Following”. Personalisation is described in body copy, not in the information architecture. | `app.js:1007-1018`; `homefeed.py:224-231` | The brief makes the personalised For You feed the homepage’s central idea. | Page title: “Research Home”. Eyebrow: “For You”. Tabs: “For You” / “Following”. When there is no signal, label the state honestly (“Recent across fields — add a paper or save a source to personalise”). Keep the provider-recency caveat. |
| P0-6 | **No pagination or progressive loading.** The API returns up to 20 items; the UI renders all of them at once. | `homefeed.py:30`; `app.js:725-727` | A feed of 20 rows is a page, not a feed. The brief requires pagination or progressive loading. | Phase 2/3 adds a “Load more” control backed by an offset/cursor in `/api/feed`. Until then, label the feed as a fixed recent set. Do not fake infinite scroll. |
| P0-7 | **Developer topology is exposed in the account menu.** A visible “Command Center” item links to `http://127.0.0.1:8501`. | `index.html:105-106` | On a deployed host the link is dead; it also leaks local infrastructure and reads as an internal tool rather than an academic product. | Remove the item from the shipped product menu. Keep developer tooling out of the user-facing shell. |

### P1 — materially weakens the professional result

| # | Finding | Evidence | Why it matters | Recommendation |
|---|---|---|---|---|
| P1-1 | **The right rail mixes four jobs and is carded.** Workspace KPIs, deadlines, researcher suggestions and source/quota notes compete in 308 px; every module is a panel with a border, 9 px radius and shadow. | `app.js:782-825`; `style.css:1548`, `1567-1569` | The brief says the feed must stay primary and the rail should exist only for value. A three-number KPI strip plus four equal cards reads as a dashboard, and private deadlines sit permanently beside a browsing surface. | Remove the KPI strip from Home (or reduce it to one inline sentence). Order the rail by user value: collaboration invitations / pending reviews (when real), followed topics, researchers to follow, deadlines, provenance. Hide empty modules instead of stacking “no data” paragraphs. No cards. |
| P1-2 | **The rail has no followed-topic module and no collaboration module.** | `app.js:776-825` | The brief lists followed topics and authorised collaboration activity as first-class feed/rail content. | Add typed contracts for topics and collaboration summaries in Phase 2; show them only when the backend can enforce membership. Do not simulate invitations. |
| P1-3 | **Page heading is sans, feed titles are serif, and serif families disagree.** Page `h2` uses UI sans at 29 px; feed titles use Constantia at `1053` then Cambria via `var(--font-reading)` at `1556`; the token says Cambria. | `style.css:1459`, `1053`, `1294`, `1556` | The hierarchy reads “app page with serif cards” rather than “publication index”. Font drift also causes platform inconsistency. | One serif stack for editorial roles (page title, For You label, feed titles, rail headings) and one sans stack for interface. Remove the duplicate Constantia rule. |
| P1-4 | **Feed metadata is crowded and partly developer-facing.** The top line carries type, open access, venue, date and “cited N× by OpenAlex”; the footer repeats “Source: OpenAlex. Retrieved …”. | `app.js:647-652`, `665` | Citation counts and retrieval timestamps compete with the title. Users need venue/date at a glance; provenance belongs in a quieter line. | Top line: type + venue + year (or date). Move open-access to a restrained status token; move citation count and retrieval time to a provenance line or details disclosure. Keep attribution, lose the console tone. |
| P1-5 | **Feed status copy is operational, not editorial.** “Retrieved … (cached). Refresh available in 12 min. Results cached up to 6 h.” | `app.js:691-698`, `720-723` | It is honest but reads like an API dashboard and takes two lines above every feed. | One human sentence: “Recent articles from OpenAlex, updated 12 minutes ago. Coverage varies by field.” Put quota/cache detail behind “About this feed”. Keep the refresh cooldown on the button label/title. |
| P1-6 | **Empty and loading states use card containers that the feed itself rejects.** Loading is a `.card` with `.loading`; empty is `.card.empty-state`. | `app.js:712`, `714-719`, `733`, `736-741` | The state UI visually contradicts the unboxed feed. | Use the same hairline-and-type language for states: a short serif heading, one sentence, one action. No empty card. |
| P1-7 | **Navigation items are 44 px rows with 7 px radius and a filled active state.** | `style.css:1436-1442` | It is competent but closer to a SaaS sidebar than an editorial contents page. | Keep 44 px targets; reduce radius to 0-3 px; active state becomes a 3 px copper left rule + ink text, no filled pill. Add a small-caps group label (“Workspace”, “Coming next”). |
| P1-8 | **Masthead is overloaded at narrow widths.** Seven actions plus search plus profile; settings disappears at 430 px; notifications/messages disappear at 900 px. | `index.html:44-110`; `style.css:1177`, `1187`, `1227` | Important controls vanish without a “more” menu; the remaining icons have no grouping logic. | At <900 px keep: menu, wordmark, search, add, profile. Move theme/settings into the profile menu; keep notifications/messages out until real. At 360 px the wordmark may shorten but must remain identifiable. |
| P1-9 | **Global search is the only search entry point on Home; there is no feed-level filter or interest affordance.** | `index.html:33-42`; `app.js:1007-1018` | The brief asks for research interests, a search entry point and relevant feed controls at the top of the feed. | Add a compact feed toolbar: search field (“Search this feed”), interest chips (real saved terms when available), and a “Personalise” link to settings. Do not invent interests. |
| P1-10 | **No explicit “saved” state on the feed card.** The button always says “Save to library”; after saving it is updated in memory, but the label logic is not visible in the card render. | `app.js:669`; save handler around `app.js:860-946` | Users cannot tell whether a paper is already saved after a reload. | Render `Saved` with a check when the item is in the library; `Save` otherwise. Back it with a real library membership field or a follow-up query. |
| P1-11 | **The “Following” tab loads lazily and can go stale after a follow/unfollow.** | `app.js:1029-1031`, `961-979`; stale flag at `974` | The stale notice is honest, but the interaction still leaves the visible list out of date. | Refresh the following feed automatically when the tab is opened and the list changed, or keep the explicit “Refresh following feed” action but place it at the top of the tab. |
| P1-12 | **CSS is duplicated far beyond two layers.** `.home-grid` is declared nine times (`633`, `636`, `1033`, `1146`, `1194`, `1548`, `1720`, `1733`, `1772`), with desktop rail widths of 320/300/308/286 px. Feed rows are boxed at `672-673`, de-boxed at `1048-1051`, and re-boxed at `1550-1554`; the rail is de-boxed at `1035-1036` and re-carded at `1567-1569`. | `style.css` as above | The last declaration wins, so the editorial layer is dead code and every future edit is a cascade lottery. | Consolidate to one block per component and delete superseded layers. Do not add a fifth `.home-grid`. |

### P2 — polish and completeness

| # | Finding | Evidence | Recommendation |
|---|---|---|---|
| P2-1 | Type and spacing are hardcoded at component level; no spacing scale tokens. | `style.css:1038-1071`, `1436-1464` | Introduce `--space-*`, `--text-*`, `--rule`, `--radius-*` tokens before new components. |
| P2-2 | Radius is inconsistent: 10 px global, 7 px nav, 8 px rail stats at `647`, 5 px author chips at `1059`, 4 px follow buttons at `1060`, 3 px ORCID at `1062`. | `style.css:647`, `1059-1062`, `1289-1291` | Define three radii only: `0` for editorial surfaces, `3 px` for controls/chips, `6 px` for overlays. |
| P2-3 | Shadow tokens exist and are used on some legacy cards, but the feed correctly has none. | `style.css:1287-1288`, `1049-1050` | Keep shadows for modals/popovers only; document “no shadow on page content”. |
| P2-4 | Date formatting mixes `dd Mon yyyy, hh:mm` and `dd Mon yyyy`. | `app.js:600-608`, `643-652` | Publication date should be date-only; retrieved/refresh time can carry time. |
| P2-5 | Author chips show up to four authors, then “+N more”; the full author line already lists ten. | `app.js:638-663` | This is useful for follow actions but visually heavy. Collapse to “Follow authors” disclosure, or show only authors with OpenAlex IDs, max three. |
| P2-6 | “Following” is both a tab and a per-author chip state; “Following” tab includes a management panel above the feed. | `app.js:731-774` | Keep the management panel but make it collapsible; the feed should start immediately. |
| P2-7 | Icon set is a mix of stroke SVGs with different weights and sizes. | `index.html:20-81`; `style.css:1443` | Standardise on 24 px viewBox, 1.5-1.65 stroke, round caps, 18 px render. |
| P2-8 | No visible keyboard shortcut for search; no `/` affordance. | `index.html:33-42` | Optional: `/` focuses search when not in an input; document it in the placeholder. |
| P2-9 | Dark theme inherits the same cool palette, not a warm-paper night mode. | `style.css:1296-1331` | If dark mode is kept, design it as “reading lamp”, not pure black: deep tide-green ground, warm ink, copper rule. |

---

## 6. State and action inventory (as built)

| Action / state | Status | Evidence |
|---|---|---|
| Load feed | Real; loading text in a card | `app.js:710-712` |
| Feed error | Real; explicit “nothing is simulated” | `app.js:700-708` |
| Empty feed | Real; explains provider vs no match | `app.js:714-719` |
| Refresh feed | Real; 15 min cooldown enforced server-side | `app.js:691-698`; `homefeed.py:235-241` |
| Switch Recent/Following | Real | `app.js:1024-1027` |
| Follow author | Real; private local list; 20 max | `app.js:619-632`, `948-960`; `homefeed.py:397-424` |
| Unfollow | Real; confirm dialog | `app.js:962-979` |
| Save to library | Real; calls `/api/feed/save` | `app.js:669`, handler around `860-946` |
| Cite | **Absent** | — |
| Open publication (labelled) | **Absent**; title and DOI links open externally | `app.js:654-656`, `667-668` |
| Add to project | **Absent**; no project model/routes | `app.js:3990-4000` |
| Search | Real; routes to Literature Discover | `app.js:183-195` |
| Notifications | Explicitly unavailable; honest modal | `app.js:197-221` |
| Messages | Explicitly unavailable; honest modal | `app.js:223-240` |
| Pagination / load more | **Absent** | `homefeed.py:30` |
| Theme toggle | Real; token swap | `index.html:72-75` |

---

## 7. Data contract and privacy

`GET /api/feed` (latest) returns:

- Feed envelope: `mode` (`personalized` / `broad` / `broad-fallback`), `queries`, `items`, `filtered_out`, `window_days`, `retrieved_at`, `errors`, `cached`, `stale`, `cooldown_seconds`, `cache_hours`, `refresh_cooldown_minutes`, `followed_count`, `follow_limit`, `follows`, `suggested_authors`, `source`, `usage.openalex`, `disclaimer` (`homefeed.py:207-221`, `287-298`).
- Item: `title`, `authors`, `author_details[]` (`name`, `openalex_id`, `orcid`, `institution`), `venue`, `publication_date`, `year`, `type`, `doi`, `url`, `oa_id`, `open_access`, `is_retracted`, `citations_openalex`, `abstract`, `retrieved_at` (`app.js:635-672`; `homefeed.py:143-158`).
- Following: same envelope plus `follows[]`, `followed_count`, `follow_limit`, `message` (`homefeed.py:301-367`).

Personalisation uses only the user’s real papers (demo papers excluded) and saved library titles; fallback is a broad recent-articles feed (`homefeed.py:9-11`, `116-140`, `258-269`).

**Privacy:** current home content is public OpenAlex metadata; private follows are per-user. There is no collaboration activity in the feed yet. Any future collaboration/review module **must** be backed by a membership-scoped endpoint; the client must never receive a private manuscript title, author list or review state it is not authorised to see. Do not model this with client-side filtering.

**Honesty:** no fake DOIs, rankings, impact factors, acceptance rates or metrics. Citation counts are real OpenAlex values and are labelled. Keep that rule.

---

## 8. Responsive behaviour (code-derived)

| Width | Behaviour | Evidence |
|---|---|---|
| ≥1200 px | 1fr feed + 308 px rail, 24 px gap | `style.css:1548` |
| 1041-1200 px | 286 px rail, 18 px gap | `style.css:1720` |
| ≤1040 px | Single column; rail becomes a 2-column grid **below** the feed, last card spans both | `style.css:1733-1735` |
| ≤1040 px | Masthead becomes flex; global search becomes an overlay | `style.css:1722-1730` |
| ≤900 px | Side rail becomes a fixed drawer under the header; 46 px nav rows; view padding 24/20 | `style.css:1737-1749` |
| ≤700 px | Feed title 19 px; rail returns to one column; feed padding 15/14; footer actions wrap | `style.css:1756-1780` |
| ≤480 px | Settings icon hidden; wordmark text 13 px | `style.css:1800-1805` |
| ≤380 px | Page padding 12/8 | `style.css:1831-1835` |

Risks: at 768 px the context rail sits **after** the entire feed, so context is effectively gone; at 360 px the masthead still carries menu, brand, search, add, theme and profile, and the feed footer actions can wrap into three lines. The final cascade uses 308/286 px rails, not the 300 px value in the earlier layer. Both widths need explicit design in Phase 1.

---

## 9. Accessibility observations

Present: skip link, focus-visible rings, 44 px nav rows, 24 px minimum on small chips, `aria-current`, `aria-busy`, reduced motion, semantic `<main>`, `<nav>`, `<article>`.

Needs verification or work:

1. **Contrast of muted text on tinted surfaces.** `--muted` on `--bg`/`--brand-soft` must be measured; several 10.5-12 px labels use muted teal on pale teal.
2. **Target size at 360 px.** Chip follow buttons are 24 px high (`style.css:1060-1063`); WCAG 2.2 AA requires 24×24 minimum, but touch comfort wants 44×44. Increase hit area without enlarging the visual chip.
3. **Focus not obscured** by the sticky masthead (2.4.11). Anchor targets and the skip link need scroll-margin.
4. **Status by colour alone** is avoided in most places, but the rail state dot (`style.css:1448`) has no text alternative beyond “Invite-only beta”; the dot is decorative, fine.
5. **Details/summary disclosure** for abstracts must have an accessible name; the summary text already names the source.
6. **Modal focus trap and restore** need verification in the live app.
7. **Reduced motion** is handled for route transitions (`app.js:4042-4047`) but the progress bar animation at `style.css:1453-1455` needs a reduced-motion stop.
8. **Tabs have no tab semantics.** They are anchors with only a class toggle (`app.js:842-843`, `1015-1017`): no `role="tab"`, `aria-selected` or `aria-current`, so assistive technology receives no selected state.
9. **Content swaps are silent.** `paintHome` replaces `#homeFeedArea` wholesale (`app.js:853-855`) with no `aria-live` region and no focus restoration, so a tab switch or feed refresh is not announced.

---

## 10. Reusable assets and constraints

Reusable:

- The de-boxed feed-row intent at `style.css:1032-1071` (currently overridden by `1548-1554`) and the serif title treatment; restore the intent rather than copying the live card.
- The warm Atlas palette as a starting point (`style.css:1-20`), plus Evidence Desk’s semantic teal/copper roles (`style.css:1247-1295`).
- The honest state copy and provenance/disclaimer pattern (`app.js:675-708`).
- The existing SVG icon language (`index.html:20-81`; `style.css:1443`).
- The v2 prototype’s parchment/tide/teal/coral palette and type roles as **reference**, not as a file to copy (`design/freebuff-ui/DESIGN_V2.md:124-143`).
- The existing `/api/feed` envelope and item fields; no backend rewrite is needed for Phase 1.

Constraints:

- No web fonts; use system-safe serif/sans stacks.
- No build step in the current app; Phase 1 design must be implementable in plain HTML/CSS/JS unless the owner approves React.
- Dark mode exists and must either be maintained or explicitly deferred; do not leave a broken half-theme.
- The beta runs without paid services; OpenAlex quota and 6 h cache are product constraints, not implementation details.
- The homepage must not depend on private collaboration data until an authorised endpoint exists.

---

## 11. Decisions requested from the owner

1. **Stack:** keep the vanilla SPA for the homepage, or approve a React/Vite migration? Recommendation: keep the existing stack for Phase 1-2; revisit React only after the homepage is accepted.
2. **Product name:** approve a neutral working name for the visible wordmark. Recommendation: “Research Platform” until naming is decided.
3. **Navigation scope:** show future surfaces as disabled “Soon” items, or hide them until they exist? Recommendation: show a compact “Coming next” group; it communicates the product vision without dead links.
4. **Right rail:** keep workspace KPIs, or remove them from Home in favour of topics/collaboration? Recommendation: remove the KPI strip from Home; keep deadlines and researcher suggestions, and add topics/collaboration only when real.
5. **Dark mode:** maintain it in the redesign, or ship light-only for the beta? Recommendation: maintain it, but treat it as a second-class theme until the light design is approved.

---

## 12. Audit verdict

The current home is **credible but unfinished as a professional research product**. Its best ideas — the de-boxed feed-row intent, serif publication titles, honest provenance and private follows — are the right foundation, but the rendered page is a rounded, shadowed card grid because the later cascade block wins. Its biggest gap is that the live visual system is a cool, dashboard-adjacent Evidence Desk, while the requested product is a warm editorial research index; the warm palette and editorial hierarchy exist in the code but are not the winning layer.

The redesign should not start from a blank page. It should consolidate the token and component layers into one warm system, restore the unboxed feed, make **For You** the page’s identity, complete the publication action set, and replace the KPI rail with genuinely useful context.

---

## 13. Cross-review record (Freebuff)

Freebuff’s independent review completed before its CLI session ended and is stored at `D:\OPEN\research-home-freebuff\.handoff\FREEBUFF_REVIEW.md` (414 lines). It was used as a cross-check, not as authority. Its central claim was verified by direct re-reading.

**Accepted and verified:**

1. **The live feed is carded, not editorial.** `style.css:1548-1554` overrides the de-boxed layer at `1032-1071`. This audit originally missed it and has been corrected throughout.
2. **The account menu exposes `http://127.0.0.1:8501` as “Command Center”** (`index.html:105-106`). Added as P0-7.
3. **Tabs lack tab semantics and `paintHome` swaps content silently** (`app.js:842-855`, `1015-1017`). Added to §9.
4. **Font drift and pill styling** are real: `.feed-title` resolves through `--font-reading` (Cambria) at `1556-1557` while the earlier layer hardcodes Constantia at `1053`; `.feed-type`/`.feed-oa` are pills at `676-681` and only partially de-pilled at `1017-1021`.
5. **The first screen is infrastructure prose, not literature** (`app.js:720-723`, `765-768`; `style.css:1565`). This matches P1-4/P1-5.

**Reference corrections (substance stands, line numbers do not):**

- The sr-only `<h1>` is `index.html:132`, not `:157`; the file has 147 lines.
- The stale-cache copy is `app.js:704-706`, not `:716-724`; `716-724` is the empty state.
- The privacy copy is `app.js:736-740` and `803-804`, not `:620-635`; that range is the author chip.
- Row provenance is `app.js:665`, not `:661`.
- `.feed-item` is `style.css:1550-1554`, not `:1549-1551`; `.feed-title` is `:1556-1557`, not `:1552`.
- `.home-grid` is declared nine times, not four; desktop widths are 320/300/308/286 px.

These are line-drift errors of 2-8 lines plus two material misreferences. They do not change the findings, but they confirm the review was code-read rather than rendered.

**Qualified or not adopted:**

- Freebuff’s proposed palette (`#F4F0E6`, `#A8452A`, etc.) was not adopted; the owner-approved **Reading Room** palette in `DESIGN_SYSTEM.md` remains the proposal. Its palette was not contrast-measured.
- Its numbered section header (`02 — For You`) and 96 px metadata gutter add structure the brief did not ask for and risk the newspaper pastiche flagged in `SKILLS_AUDIT.md` §7. The wireframe keeps a simpler page head.
- Its “no Open action” recommendation depends on an in-app record page that does not exist. The brief’s explicit `Open at publisher` label remains the honest interim action.
- Its “two modules maximum” rail is directionally right but conflicts with the brief’s longer rail inventory. The resolution is: only modules with real data, ordered by value, no KPI strip, no cards.

**Limits stated by Freebuff itself:** no app render, no screenshots, no build/test run, dark theme not read, server-side authorisation of `/api/feed` not inspected. Those limits are accurate and are not overridden by this cross-review.
