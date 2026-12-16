# Shell v3 — Design directions for Researca

**Status:** owner decision pending  
**Scope:** whole app shell — tokens, masthead, left rail, page header, content grammar, states, responsive  
**Author:** OpenCode (subagent `ui-ux-designer` failed on provider usage limit; this document is source-review only, no live site screenshots were inspected)  
**Files affected when implemented:** `research_hub/static/style.css`, `research_hub/static/index.html`, `research_hub/static/app.js` (shell layer only; page-level screens phased in later)

---

## 1. Current shell problems (file:line)

| # | Problem | Evidence |
|---|---------|----------|
| S1 | Three overlapping token systems in one stylesheet (warm Atlas, cool chalk/pine, mineral Evidence Desk). Later blocks override earlier ones by accident. | `style.css:1–20`, `838–858`, `1247–1295`, `1548–1573` |
| S2 | Feed is de-boxed at `1032–1071` but re-boxed at `1548–1554` (panel, 9 px radius, shadow, brand spine, hover lift). Rendered result is rounded cards, not editorial rows. | `style.css:1032–1071`, `1548–1554` |
| S3 | Home masthead carries seven actions plus search; notifications/messages disappear under 900 px with no "more" menu. | `index.html:44–110`, `style.css:1177` |
| S4 | Rail is four carded modules competing equally (KPIs, deadlines, researchers, source note). | `app.js:776–825`, `style.css:1567–1569` |
| S5 | Page title uses sans UI (`–font-ui`) while feed titles use serif; serif families disagree (Constantia at `1053`, Cambria via `–font-reading` at `1556`). | `style.css:1459`, `1053`, `1294`, `1556` |
| S6 | Visible developer link to `http://127.0.0.1:8501` in the account menu. | `index.html:105–106` |
| S7 | No loading / empty / error / permission-denied state grammar that matches an unboxed feed; states use `.card` containers the feed rejects. | `app.js:712`, `714–719`, `733`, `736–741` |

---

## 2. Reference lineages (design knowledge only)

These are general patterns from well-known research/product shells, cited for lineage only — not copied:

| Reference | Borrow | Reject | Fit for Researca |
|---|---|---|---|
| Semantic Scholar / OpenAlex feed | title-first row, provenance line under title, open-access badge, citation count as metadata | prominent KPI tiles above feed, sponsored content | strong fit |
| Connected Papers | graph as optional detail surface, never the homepage default | force-graph as the only entry point | fit as optional tab |
| Elicit | extraction table, one-line paper cards, honest source labels | simulated answers, fake authors | fit for Literature & integrity |
| Readwise Reader | de-boxed article list, serif titles, small cues in margins, reading-progress honesty | reading-time estimates presented as fact | fit for reading list/portfolio |
| Zotero | library-first shell, collections sidebar, item detail pane | local-only data model assumptions | fit for My Library direction |
| Notion | collapsible rail, page-as-surface, toggle visibility | block editor complexity, fake empty states | fit for shell structure |
| Linear | keyboard-first nav (`k` shortcut), 44 px touch targets, dense but not cramped | dark-only default, heavy brand colour | partial fit for controls |
| Stripe / Vercel dashboard | one-column content at wide breakpoints, section headers with actions, honest empty states | pricing upsells in shell | partial fit for masthead density |

---

## 3. Direction A — "The Reading Room" (editorial index)

**Thesis:** A single wide column of publication rows with serif titles and small metadata cues. The feed is the page; the rail exists only for value. Copper for attention, teal for actions, tide navy for the spine.

### Information architecture
- **Workspace:** Research home, My library, Saved, Documents, Writing (paper-draft editor)
- **Coming next:** Discover, My projects, Collaborations, Manuscript studio, Research intelligence, Publishing, Journal selection (each with visible "Soon" tag, `aria-disabled`, honest tooltip)
- Settings moves into the profile menu; Admin goes to `/admin` (server-gated, hidden unless owner)

### Masthead
- Sticky, one brand wordmark, search input ("Search literature"), Add paper button, theme toggle, profile menu
- No notifications/mail until backed by real endpoints
- Search has `aria-label`, autocomplete, `/` shortcut focus

### Left rail
- Tide navy spine, 260 px desktop, collapses to 72 px icon rail, hidden under 768 px (drawer under hamburger)
- 44 px rows, 0–3 px radius, active state = 3 px copper left rule + ink text (no filled pill)
- Small-caps group labels ("Workspace", "Coming next")

### Content surface
- Page header: serif eyebrow ("For You") + h1 ("Research Home") + one-line description
- Feed rows: unboxed, top hairline only, serif title at 22 px, type + venue + year in muted line below
- Footer actions row: Open / Cite / Save / Saved / Add to project (unavailable until project model exists, labelled reason)
- No cards, no shadows on page content, no gradients

### Typography
- Serif (`–font-display`): page title, eyebrow, feed titles
- Sans (`–font-ui`): controls, nav, authors, metadata
- Mono (`–font-mono`): DOIs, identifiers only

### Colour tokens (light)
| Token | Hex | Role |
|---|---|---|
| `–paper` | `#F3EBDD` | page ground |
| `–sheet` | `#FCF8EF` | modal / popover surface |
| `–wash` | `#EDE4D4` | hover / selected row |
| `–ink` | `#1C2A2E` | primary text |
| `–ink-2` | `#45565A` | secondary text, authors |
| `–muted` | `#566565` | metadata, labels, provenance |
| `–rule` | `#D8CCB8` | decorative hairline |
| `–rule-strong` | `#8D7D65` | input borders |
| `–tide` | `#14353C` | rail spine |
| `–teal` | `#155E63` | links, primary action |
| `–copper` | `#A65C3B` | active rule, dot, attention |
| `–copper-ink` | `#8A4528` | copper text (AA pass) |

### Dark theme
"Reading lamp" — `#0F1C1E` ground, warm off-white ink, teal `#7FC6C4`, copper `#D69A78`. If dark mode is deferred, remove the toggle rather than ship a half-theme.

### Spacing / radius
- Radius: 0 editorial surfaces, 3 px controls/chips, 6 px overlays
- Shadows: overlays only (modals/popovers), never page content

### Motion
- Transform-only transitions; no opacity fades on gradient panels (compositor wash-out issue from sign-in page)
- Reduced motion respected globally

### States
- Loading, empty, error, unavailable, signed-out, permission-denied all use hairline + type language (serif heading, one sentence, one action)
- No empty cards, no fake invitations

### Responsive
- 360: single column, rail drawer, masthead shortened to wordmark + menu + profile
- 768: rail collapses to icons, single feed column
- 1024: rail 260 px, feed + rail side by side
- 1200+: feed 72ch max reading measure, rail 308 px

### Accessibility
- Skip link, visible focus rings, `aria-current` on active nav, `aria-busy` on transitions, reduced motion

### Regression risks
- Late CSS blocks still override tokens until all legacy layers are deleted in one pass
- `app.js` references 148 IDs; shell restoration must keep every unconditional startup ID (`themeToggle`, `globalSearchForm`, `addPaperBtn`, `searchToggle`, `notifBtn`, `settingsBtn`, `profileBtn`, `appShell`, `navToggle`, `topnav`)

---

## 4. Direction B — "Workbench" (tool-first)

**Thesis:** A dense, keyboard-first shell for active researchers. Global search at the top, list views by default, commands via `/` and `k`, minimal chrome.

### Information architecture
- Top: global search bar spanning full width; below it, view switcher (List / Graph / Map optional)
- Left rail: filters + saved collections, not navigation
- Right rail: quick actions (Add paper, Import, Export) only when relevant
- Admin and Settings in profile menu, server-gated

### Masthead
- Search-first: input with `aria-label`, `Enter` submits, Esc clears
- Brand mark small, left-aligned
- Profile and theme on right

### Left rail
- Narrower (220 px), scrollable filter stack: source, type, date range, access, saved status
- Active filters shown as chips with remove buttons

### Content surface
- List grammar: compact rows, sans titles (denser than Reading Room), metadata inline
- Primary action per row: Open (external link with `rel="noopener"`)
- Secondary: Save, Cite, Add to project
- Provenance line smaller, muted

### Typography
- Sans first (`–font-ui`): titles, controls, metadata
- Serif (`–font-reading`): abstracts only, inside disclosure
- Mono: DOIs

### Colour tokens (light)
- Ground: near-white `#FAFAFA`, ink `#0F172A`, brand blue `#2563EB`, accent emerald `#047857`, copper `#B45309` for attention only

### Dark theme
- `#020617` ground, `#F8FAFC` ink, brand blue `#3B82F6`

### Spacing / radius
- Radius: 4 px controls, 8 px overlays; shadows on tables only for hover row

### Motion
- Fast transform transitions, no opacity on panels

### States
- Inline error under search, empty list with "No results — try Crossref or OpenAlex", loading skeleton rows

### Responsive
- 360: rail hidden, search full width, single column
- 768+: rail visible left, results column right
- 1024+: three-column optional (filters / results / detail)

### Accessibility
- `/` focuses search globally (when not in input), focus trap in modals, visible focus rings

---

## 5. Direction C — "Studio" (manuscript-first)

**Thesis:** The app feels like a private writing studio. Manuscripts and drafts are primary; literature is supporting material. Large serif headings, quiet surfaces, copper attention dots.

### Information architecture
- Top-level tabs: My manuscripts, Literature, Projects, Submissions
- Rail: current manuscript status, collaborators (when real), due dates (when real)
- Settings and Admin in profile menu

### Masthead
- Large wordmark left, "Create manuscript" primary button right, search secondary

### Left rail
- Project stack: active manuscript card (server-backed, never fake), next deadline if real, collaborators list if non-empty; hide when empty

### Content surface
- Serif h1 per section, generous whitespace, copper dots for section breaks
- Manuscript rows show word count, last edited, journal target (server-backed only)
- Literature rows smaller, secondary

### Typography
- Serif for nearly all text (page titles, section labels, manuscript titles, citations)
- Sans for buttons, form controls, small metadata
- Mono for DOIs

### Colour tokens (light)
- Ground: warm off-white `#FAF6EE`, ink `#222`, copper `#B45309` for section dots, slate `#475569` for metadata, teal `#059669` for saved/verified

### Dark theme
- `#1C1917` ground, `#F5F5F4` ink, copper `#D97706`, teal `#34D399`

### Spacing / radius
- Radius: 0 editorial, 6 px controls, 12 px modals
- Shadows: modals only

### Motion
- Gentle slide-in for panel openings, no fades

### States
- Empty manuscript state with "Create your first manuscript" (real action, not fake data)
- Unavailable tabs with reason text

### Responsive
- 360: rail drawer, tabs become segmented control under masthead
- 768+: rail visible, tabs horizontal
- 1024+: wide manuscript column + rail

### Accessibility
- Large touch targets, visible focus, reduced motion

---

## 6. Recommendation

**Approved direction: A — The Reading Room.**

Trade-offs:

| Direction | Strength | Risk | Best for |
|---|---|---|---|
| A Reading Room | Editorial, matches product principles (feed is page, provenance is feature, honest states) | Requires deleting dead CSS layers in one pass; serif titles on small screens need care | Private research workspace, publication-centric |
| B Workbench | Dense, keyboard-native, familiar to researchers who use many tools | Can feel like a database, less "research" personality | Power users with large libraries |
| C Studio | Strong manuscript identity, warm | Literature feels secondary; less suited to discovery-first homepage | Writing-heavy workflows |

**What to explicitly reject:**
- KPI tiles above the feed (violates "feed is the page")
- Rounded shadowed cards as the default row (current S2 defect)
- Forced dark mode or half-finished dark theme
- Developer links (`127.0.0.1`) in the shipped menu (S6)
- Fake invitations, counts, or metrics anywhere

---

## 7. Phased implementation plan

| Phase | Scope | Files to change | Regression risk |
|---|---|---|---|
| Shell-only | One token block, masthead, rail, page header, responsive breakpoints, state grammar | `style.css`, `index.html`, `app.js` shell wiring | High — late CSS blocks must be removed, not appended |
| Page-level | Apply row grammar to feed, portfolio, papers, documents | `app.js` route render functions | Medium — per-route state |
| Nav expansion | Wire "Coming next" items to real routes or honest unavailable states | `index.html`, `app.js` | Low if server-gated |
| Dark theme | Full light/dark pair set | `style.css`, `app.js` theme toggle | Low |

Do not add a fifth `.home-grid` block or another `:root` override. Delete superseded layers in one commit.

---

## 8. Accessibility summary

- Skip link present (`index.html:13`)
- Visible focus rings on all interactive elements
- `aria-current` on active nav; `aria-busy` during route transitions
- `aria-label` on search, theme toggle, profile menu
- `/` focuses search globally when not in an input
- Colour pairs all ≥ 4.5:1 for text, ≥ 3:1 for non-text controls
- Reduced motion respected globally
- 44 px minimum touch targets on rail rows and buttons

---

## 9. Owner decision sheet

| Option | One-line trade-off |
|---|---|
| A — Reading Room | Editorial and principle-aligned; needs one clean CSS pass to remove dead layers |
| B — Workbench | Dense and keyboard-native; risks feeling like a generic database tool |
| C — Studio | Warm and manuscript-centric; deprioritises discovery and literature |

Please reply with **A / B / C**, or request changes before implementation.

---

## HANDOFF

**What was done:** Researched current shell evidence (`style.css`, `index.html`, `app.js`, UI audit), drafted three shell directions with tokens, IA, responsive behaviour, states, accessibility, and implementation phases.  
**Files created:** `docs/design/shell-v3/DIRECTIONS.md` (this document), `docs/design/shell-v3/HANDOFF.md`  
**Limitations:** No live site screenshots inspected (subagent hit provider usage limit); reference lineage is general design knowledge, not browse citations. No application files were edited.  
**Recommended next step:** Owner selects A / B / C; then create an implementation worktree and begin Phase shell-only.
