# Homepage Design Brief — Research Home / For You

**Phase:** 0
**Status:** proposed, awaiting owner approval
**Working product name:** Research Platform (placeholder; final naming is an owner decision)
**Design direction:** **The Reading Room** — a research index, not a dashboard.

---

## 1. Objective

Design a homepage that a research scholar would recognise as a serious academic product within five seconds: a calm, source-linked **For You** feed at the centre, a compact contents rail at the left, and context at the right only where it earns its place.

The page must look like it was designed by an experienced editorial product team. It must not look like a generic AI dashboard, an admin template, a chat product, or a social feed.

Success is not “the page renders”. Success is: the hierarchy is obvious, the metadata is trustworthy, every action is real or explicitly unavailable, and the page remains usable at 360 px and with a keyboard.

---

## 2. Audience and jobs

| Audience | Primary job on Home | What they need from the page |
|---|---|---|
| Research scholar / PhD student | Keep up with their field and followed authors | Relevant recent papers, clear venue/date, fast save, low noise |
| Academic researcher | Decide what to read next | Title/author/venue scan, abstract preview, DOI/provenance |
| Independent researcher | Find credible work without institutional access | Open-access signals, verified source links, no paywall tricks |
| Research team member | See what is moving in their projects | Authorised collaboration activity, review requests, deadlines |
| Institution / lab lead | Oversee a portfolio without wading through a dashboard | Compact context, clear navigation, no invented metrics |

The homepage is a **reading surface first** and a workspace second. Project management, manuscript editing and analytics belong on their own surfaces.

---

## 3. Design principles

1. **The feed is the page.** The central column owns the visual weight. Navigation and context are quiet, narrow and secondary.
2. **Editorial hierarchy over card repetition.** Hairline rules, type scale and whitespace create structure. No stack of rounded cards, no KPI tiles, no shadows on page content.
3. **Provenance is a feature.** Every row says where it came from and why it is in the feed. Source, retrieval time and coverage caveats are visible but quiet.
4. **One accent.** Copper marks attention, active state and provenance. Teal is the working link/action colour. Nothing glows.
5. **Warm paper, cool ink.** Parchment ground, deep tide navigation, teal actions, muted copper signal. The page should feel like a printed journal, not a glass panel.
6. **Honest by construction.** No invented people, DOIs, rankings, impact factors, acceptance rates or activity. Empty states say what is missing. Future features are labelled, not faked.
7. **Private by architecture.** Private manuscripts and restricted collaboration never enter a feed payload unless the signed-in user is a member. Client-side filtering is not a privacy control.
8. **Readable at every width.** The feed keeps a comfortable measure; controls grow to touch size; nothing essential disappears without an alternative.

---

## 4. The three regions

### A. Left rail — Contents

**Purpose:** orientation and navigation, not decoration.

- Product identity at the head of the rail: a restrained wordmark + “Research Platform” placeholder. No HAXNO product branding.
- Group label: **Workspace**.
- Working items (existing routes only):
  - Research Home
  - Discover (Literature → Discover)
  - Library (saved literature)
  - Papers & submissions
  - Documents
  - Journal Finder
  - Literature & integrity
  - Portfolio / Research Profile
- Group label: **Coming next** — disabled items with a visible `Soon` marker and `aria-disabled="true"`:
  - My Projects
  - Collaborations
  - Manuscript Studio
  - Research Intelligence
  - Publishing
- Foot: Settings, theme control, account, “Invite-only beta”.
- Active state: 3 px copper left rule + ink text. No filled pill, no rounded block.
- Row height: 40-44 px; icon 18 px; label 13.5 px sans.

**Why:** the product’s full lifecycle should be legible without pretending every surface is live. The “Coming next” group is honest and communicates ambition.

### B. Main column — For You

**Masthead / utility strip (thin, light):**

- Breadcrumb: `Research Home / For You` (or just the page title).
- Global search: “Search literature, authors or DOI” with a visible submit action.
- Add paper (primary action), notifications (only when real), profile.
- No full-width dark masthead on the homepage; the dark tide belongs to the rail. If the shell must stay as-is for Phase 2, keep the masthead but reduce it to a 56 px utility bar and remove duplicate actions.

**Page head:**

- Eyebrow: `RESEARCH HOME` in 11 px small caps, letter-spaced.
- Title: `For You` in editorial serif, 38-44 px desktop, 30-32 px mobile.
- Deck: one sentence — “Recent work matched to your research terms and the researchers you follow.”
- Right: `Refresh` (secondary) and `Personalise` (text link to settings).
- A single hairline rule closes the head.

**Interest line:**

- `Based on: “term one”, “term two” · 4 researchers followed · Edit`
- Terms are real values from the feed contract (`queries`), not invented labels.
- If there are no terms: “No research terms yet — add a paper or save a source to personalise this feed.” with a real link.
- No chip carousel, no decorative tags.

**Feed toolbar:**

- Filter tabs as underlined text: `All` · `Following` · `Open access` · `Reviews`.
- A compact “Filter this feed” input for client-side filtering of loaded rows; Enter hands the phrase to global search.
- Result count: “20 recent works” (real).
- On mobile, the filter row scrolls horizontally; the filter input collapses into a search icon.

**Feed rows:**

Each row is an `<article>` separated by a 1 px rule, no card.

| Order | Element | Treatment |
|---|---|---|
| 1 | Provenance kicker | 10.5-11 px small caps: `FOLLOWING` / `TOPIC MATCH` / `BROAD RECENT`; optional “why” text |
| 2 | Title | Serif, 21-22 px desktop / 19 px mobile, 1.25 line-height, max 3 lines; links to the publication |
| 3 | Authors | 13.5 px sans; first 3 + “et al.”; followed authors get a quiet `Following` marker, not a pill |
| 4 | Venue + date | 12.5 px muted: `Journal name · 2026`; no citation count in the primary scan line |
| 5 | Abstract preview | 15 px serif or sans reading face, 2-line clamp with “Abstract” disclosure; max 72-78 ch |
| 6 | Actions | `Open` · `Cite` · `Save` · overflow `Add to project` (disabled until Phase 3) |
| 7 | Provenance | 11.5 px muted: `OpenAlex · DOI 10.… · retrieved 9 Dec 2026`; DOI is a link |

Open-access status is a small text token (`OPEN ACCESS`) next to the venue, not a green pill. Type (`Article` / `Review`) is a quiet kicker, not a badge.

**Actions:**

- `Open`: external link; `target="_blank" rel="noopener"`.
- `Cite`: opens a small modal with a plain-text citation, “Copy citation”, and “Generated from provider metadata — verify before use.” Disabled when author/year/venue are insufficient, with a reason.
- `Save`: toggles Saved; optimistic UI with rollback on error.
- `Add to project`: visible in an overflow menu as disabled with “Projects arrive in Phase 3”, or omitted until the project model exists. Never a dead primary button.

**States:**

- Loading: skeleton rows using the same rule/type geometry, with `aria-busy="true"` and a text status. No spinner in a card.
- Empty (no items): serif heading “No recent works to show”, one sentence explaining provider vs no match, one action (`Search literature`).
- Empty (no signal): “This is a broad recent feed” with a real path to add a paper or save a source.
- Error: inline notice above the feed; if cached results exist, label them “Last cached results”; if not, “Live data could not be loaded — nothing is simulated.” Include provider name and a retry.
- Refreshing: button shows a progress state and the cooldown; the feed does not jump.
- Stale: a quiet banner above the list with the cached timestamp.

**Pagination:** “Load more” at the end of the list, backed by a real offset/cursor. Until the API supports it, label the feed “20 recent works” and omit the control. Do not fake infinite scroll.

### C. Right rail — Context

Use only modules with real data. Order by user value:

1. **Your research terms** — the actual `queries`; each links to a filtered search; “Edit” goes to settings.
2. **Collaboration** — invitations / reviews awaiting you, only when an authorised endpoint exists. Never render for non-members.
3. **Researchers to follow** — real `suggested_authors`; follow is private; show institution and ORCID when present.
4. **Upcoming deadlines** — real `upcoming_deadlines`; only if non-empty; max 3.
5. **About this feed** — source, cache, refresh cooldown, coverage caveat, link to data sources.

No workspace KPI strip. No “papers / in review / decided” numbers on Home; those belong to Portfolio or Papers. No fake activity.

Rail module style: no card, no shadow; a 1 px top rule, a small-caps label, a serif heading, rows separated by dashed rules. Width 296-304 px. Sticky below the utility bar with its own scroll only if it exceeds the viewport.

---

## 5. Functional scope

### Real in Phase 2 (design + frontend)

- For You feed rendering from `/api/feed`.
- Following filter from `/api/feed/following`.
- Save / unsave (existing API).
- Follow / unfollow authors (existing API).
- Open publication and DOI links.
- Cite modal generated from available metadata, with a verification caveat.
- Client-side filtering of loaded rows (type, open access, following).
- Global search handoff to Literature Discover.
- Refresh with cooldown.
- Loading, empty, error, stale and refreshing states.
- Responsive layouts at 1440, 1024, 768 and 360 px.
- Keyboard and screen-reader support.

### Real in Phase 3 (functional integration)

- Load more / pagination backed by the API.
- Add to project (requires project model + membership checks).
- Saved-state persistence in the row.
- Collaboration activity (requires authorised endpoint).
- Notifications only when the backend has real notifications.

### Explicitly unavailable for now

- Public profiles, follower counts, likes, comments, direct messages.
- Fabricated metrics, rankings, impact factors, acceptance probabilities.
- Private manuscripts in the feed.
- AI assistant buttons or decorative “insights”.

---

## 6. Content rules

- Use real OpenAlex metadata or clearly labelled fixture data. Never invent a DOI, author, venue or date.
- Citation counts, when shown, are labelled “cited N times in OpenAlex” and moved out of the primary scan line.
- Never claim “peer-reviewed”, “high impact”, “indexed”, “Q1” or similar unless a verified source provides it.
- “Latest” means recently published or indexed by the provider; coverage varies. Keep this caveat accessible from “About this feed”.
- Author identity comes from OpenAlex and is not independently verified; keep the existing disclaimer.
- Empty states must say whether the provider returned nothing or the query matched nothing.
- Future features carry a visible `Soon` label and an accessible reason.

---

## 7. Non-goals

- Redesigning Portfolio, Papers, Documents, Journal Finder or Literature.
- Replacing FastAPI or the vanilla SPA with React in this phase.
- Building a new recommendation model.
- Adding social features.
- Creating marketing hero sections or a landing page.
- Copying the v2 prototype’s screens or branding.

---

## 8. Success criteria

The homepage is accepted only when:

1. A first-time viewer identifies the product as an academic research platform, not a generic SaaS dashboard.
2. The feed title, authors, venue and date are scannable in one pass; the abstract is available but not dominant.
3. Every visible action works or is explicitly marked unavailable with a reason.
4. No private manuscript or restricted collaboration data appears for an unauthorised user.
5. No fabricated DOI, metric, ranking or person appears.
6. The layout works at 1440, 1024, 768 and 360 px without horizontal scrolling or lost actions.
7. Keyboard-only navigation reaches the feed, filters, actions and rail; focus is always visible.
8. Text meets WCAG 2.2 AA contrast; touch targets meet 24×24 minimum and 44×44 where practical.
9. Loading, empty, error, stale and refreshing states are designed and implemented.
10. The production build and existing tests pass; no new console errors.
11. HAXNO is not visible as the product brand.
12. The v2 prototype remains untouched.

---

## 9. Constraints and open decisions

**Constraints**

- Keep the existing FastAPI + vanilla SPA unless the owner approves a migration.
- System-safe fonts only; no external font requests.
- OpenAlex quota, 6 h cache and 15 min refresh cooldown are real product constraints.
- The feed remains public-metadata-only until private collaboration endpoints exist.
- The dark theme either ships consistently or is explicitly deferred.

**Decisions needed before Phase 1 sign-off**

1. Product wordmark/name for the mockups.
2. Navigation model: “Coming next” disabled group vs hidden future items.
3. Right rail: confirm removal of the workspace KPI strip from Home.
4. Lead item: allow a larger “top match” row when personalisation is real, or keep all rows equal?
5. Dark mode: maintain in Phase 1 or defer.
6. Stack: confirm the vanilla SPA for Phase 2.

Recommended answers: neutral placeholder; visible “Coming next” group; remove KPIs; no special lead item until match quality is proven; maintain dark mode; keep the vanilla SPA.
