# Phase 0 — Freebuff review: Research Home

Reviewer: Freebuff (independent UI/UX + research-product design review)
Scope: audit and direction only. No implementation. No code, test, data or doc files were edited.
Repo state: branch `research-home-freebuff-audit`, scoreboard not consulted for edits.

---

## 1. Verdict

**Partly credible, not yet a professional academic product.** The honesty engineering behind the
feed is genuinely good and rare: real OpenAlex works, validated dates, no fabricated rows, explicit
"nothing is simulated" errors. What undermines it is the surface. The homepage still reads as a
tool wearing a serif: a permanent dashboard rail, cache/quota prose above the first paper, and —
decisively — feed rows re-boxed into rounded, shadowed, hover-lifting cards by a later stylesheet
block (`style.css:1549-1553`), which overwrites the editorial overrides written for exactly that
row (`style.css:1032-1071`). **Single biggest gap:** there is no composed reading surface; the
cascade says "SaaS card grid", and the cascade wins.

*(99 words.)*

---

## 2. What works

1. **Filtering happens before presentation, not in the view.** `homefeed.py:224-298` drops
   future-dated and implausible records (`_sane`), dedupes, caps at `FEED_LIMIT`, and attributes
   every item with `retrieved_at`. Honesty is structural, not a disclaimer sticker.
2. **Fallback is narrated instead of hidden.** `homefeed.py:232-247` distinguishes `personalized`,
   `broad-fallback` and `broad`, and `app.js:679-697` renders that as a sentence rather than
   silently serving unrelated papers.
3. **Stale-cache honesty.** `homefeed.py:280-283` returns the previous payload with `stale=True`
   and the live error, and `app.js:716-724` says "last cached results are shown". No invented rows.
4. **Follows are deliberately small and private.** `homefeed.py:179-221` builds suggestions from
   authors on the page, excludes the signed-in user by ORCID, dedupes, and `app.js:620-635` explains
   "no public profile, follower count, likes or comments". No social counters anywhere.
5. **Card content is escaped, not trusted.** Every interpolated value in `homeFeedCard`
   (`app.js:638-676`) goes through `esc()`; the author line degrades to "Authors unavailable"
   rather than blank space.
6. **Real reading typography exists in the feed title.** `style.css:1046-1050` sets the record title
   in a serif at 21px/1.25 with negative tracking — the one place the current UI already sounds like
   a journal rather than a dashboard.

---

## 3. Findings (prioritised)

### P0-1 — The visible brand is still HAXNO, plus a localhost dev link

`research_hub/static/index.html:6` (meta description), `:8` (`<title>`), `:30`
(`<b>HAXNO</b><span>Research Hub</span>`), and the inline favicon at `:9` (same mark, embedded).
`index.html:105-106` adds a profile-menu item linking to `http://127.0.0.1:8501` labelled
"Command Center".

**Why it matters:** the brief forbids HAXNO as the visible product brand, and a link to a developer
dashboard is the clearest possible tell that this is an internal tool, not an academic product. On a
deployed host that link is also dead and leaks the local topology.

**Recommendation:** replace all four visible strings with a neutral product name ("Research
Platform" until the owner decides), remove the Command Center item from the account menu entirely,
and re-cut the favicon as a typographic mark (a rule + monogram) rather than the current
document-with-dot. Keep `HAXNO` in code, repo, and docs only.

### P0-2 — A later stylesheet block re-turns the editorial feed into generic SaaS cards

`style.css:1549-1551` sets `.feed-item` to `padding:18px 19px; background:var(--panel);
border:1px solid var(--line); border-left:3px solid var(--brand); border-radius:9px;
box-shadow:var(--shadow)`, and `:1550-1551` adds `transform:translateY(-1px)` plus a stronger
shadow on hover. That block comes *after* the deliberate de-boxing at `style.css:1032-1044`
(`.feed-item{background:transparent;border:0;border-top:1px solid var(--line);border-radius:0;
box-shadow:none}`). The same file defines `.home-grid` four times (`:633`, `:1033`, `:1148`,
`:1549`, `:1722`) with three different rail widths (320/300/308/286) and two different mobile
orders (`:637` `order:-1`, `:1147` `order:0`).

**Why it matters:** this is the exact look the brief calls "a generic AI-generated SaaS dashboard" —
every row is a rounded floating card with a coloured left spine, a shadow and a lift on hover. The
editorial rules exist but are dead code, and the duplicated blocks make every future change a
cascade lottery.

**Recommendation:** collapse to one block per component. Feed row = hairline top rule, no
background, no radius, no shadow, no transform on hover; hover changes only the rule colour and
underlines the title. Put the design tokens (`--rule`, `--space-*`) in one place and delete the
superseded blocks rather than appending a fifth override.

### P0-3 — The feed row cannot do what a research reader must do

Today a row offers a type pill, an OA pill, a muted metadata line, a title link that jumps straight
to the publisher, an abstract in `<details>`, author chips, a DOI button, and "Save to library"
(`app.js:646-676`; actions at `:660-670`). Missing: **Cite**, **Add to project**, and an in-product
**Open** (the only "open" is an external DOI jump through the title).

**Why it matters:** the required preview content list is title, authors, journal, date, abstract
preview, DOI/source link, save, cite, open, add to project. Four of those ten are absent, and
"Open" silently means "leave the product" — the user cannot read a record, only be ejected to a
publisher page.

**Recommendation:** a fixed action row per row: `DOI ↗ · Save · Cite · Open · Add to project`.
Cite opens a citation panel (formatted reference + copy, source-labelled). Open goes to an in-app
record view when one exists; if it does not, label it `Open at publisher ↗` and say so in the
tooltip. Do not present a title as the only affordance when it performs an invisible external jump.

### P1-4 — The right rail is always on, always four modules, and identical on both tabs

`app.js:777-825` always emits: "Your workspace" stats, "Upcoming deadlines", "Researchers to
follow", and "Where this feed comes from". It is mounted unconditionally by
`app.js:1029` (`$("#homeRail").innerHTML = homeRailHTML()`) on both *Recent works* and *Following*,
and on narrow screens the whole stack renders after the feed (`style.css:1146-1148`).

**Why it matters:** the brief says the right panel is used "only where valuable". Four equal
modules, each with a heading plus body copy, is the dashboard pattern the product is trying to
escape; it also puts private manuscript deadlines and workspace counts permanently beside a
browsing surface. On mobile it becomes a wall of modules after the first card.

**Recommendation:** make the rail contextual and capped at two modules. *For You*: one "Your
workspace" ledger (numbers only, no button) + "Where this feed comes from" (one line, expandable).
*Following*: only the follow list. A record page gets its own margin module (provenance, citation).
Below ~1040px, drop the rail to a single collapsible "Desk" strip under the first three items; do
not stack four modules.

### P1-5 — Hierarchy and naming: no "For You", three names for the same page, no section header

`app.js:1006-1013` renders `<h2>Your research workspace</h2>` with the lede "Discover recent
literature, keep manuscripts moving…"; the nav says "Research home" (`index.html:118`); the
document title is "Research Home" via the `sr-only` `<h1>` (`index.html:157`); the tabs are "Recent
works" / "Following" (`app.js:1016-1017`) — not "For You". The feed itself has no heading, no
count, and no provenance line at section level: metadata starts inside each row
(`app.js:648-651`), packing type, access, venue, date and citation count into one 12px line.

**Why it matters:** a reader cannot tell what section they are in, how many works are shown, or
what the feed is. The journal is not a distinct field; it is a fragment between two commas next to
a citation count, so the eye cannot scan venue at all. Dates are plain text, not `<time datetime>`,
so they are neither machine-readable nor parseable by assistive tech.

**Recommendation:** one name — a numbered section header `02 — For You` with a right-aligned
provenance note (`OpenAlex · 60-day window · 20 works`) and a rule beneath it. Row metadata becomes
three distinct slots: journal (UI 12.5 semibold), date (`<time>` in mono 11.5), type/OA as plain
small caps text (not pills). Move the citation count out of the byline entirely (see P1-6).

### P1-6 — Operations prose and state surfaces sit in front of the content

Two lines of cache/quota explanation render above every feed: `app.js:720-723` and `:765-768`,
produced by `homeLatestMeta`/`homeFreshness` (`app.js:679-706`), inside `.feed-status` which
`style.css:1565` gives `padding:12px 14px; background:var(--surface2); border-radius:8px` — a grey
dashboard chip directly under the tabs. The same information repeats per row ("Source: OpenAlex.
Retrieved …", `app.js:661`) and again in the rail (`app.js:816-824`, including "OpenAlex calls
today: N / limit").

**Why it matters:** the first thing a reader meets is infrastructure, not literature. It is also
the *only* place the app shows a bare numeric quota, which reads as an internal console. And
DESIGN_V2 principle 5 explicitly asks for honesty that is "composed, not stamped" — no repeated
disclaimers. `citations_openalex` rendered as `cited N× by OpenAlex` (`app.js:652-653`) is
similarly a metric in a byline with no interpretation.

**Recommendation:** one provenance line at section level (source, window, retrieval time,
cache state, expandable for quota/cooldown), removed from every row and from the rail. Errors keep
their `.notice bad` treatment — that is the honest, load-bearing case. Either drop the citation
count or move it to the record page under a heading that says what it is ("Cited by N records in
OpenAlex, as of <date> — not an impact factor").

### P1-7 — Type, colour, radius and spacing drift from both the tokens and DESIGN_V2

Tokens declare `--bg:#F1F5F6`, `--panel:#FFFFFF`, `--radius:10px`, `--font-reading:"Cambria"…`
(`style.css:1242-1295`) on a cool blue-grey page. DESIGN_V2 §5 specifies parchment page
`#F7F4EE`, sheet `#FFFDF8`, rule `#D8CEBC`, and radius 2px for controls (`DESIGN_V2.md:105-150`).
The feed block then bypasses the token: `.feed-title` and `.rail-stats b` hardcode
`"Constantia","Cambria",Georgia` (`style.css:1046`, `:1045`), while `.feed-title` at
`style.css:1552` resolves to `var(--font-reading)`, i.e. Cambria — two different serifs for the
same row depending on which block wins. Pills are the default for labels
(`.feed-type`, `.feed-oa` at `style.css:676`, `:1021`) where DESIGN_V2 reserves pills for counts.
Spacing is ad hoc: `20px 0`, `30px`, `14px`, `11px`, `16px` with no scale.

**Why it matters:** a scholarly surface is made of consistent rules, measure and rhythm. Temperature
and radius are the fastest tell between "publication" and "app"; hardcoded families also mean a
future font change touches layout in several places instead of one.

**Recommendation:** adopt the direction in §4 below: warm paper, 2px controls / 0px rules, one
serif for titles only, one mono for identifiers, a 4/8/12/24/32/48/64 scale, and no new literal
hex or font stack outside `:root`.

### P1-8 — States and semantics are under-specified for keyboard and screen-reader use

Tabs are anchors with a class toggle only (`app.js:1015-1017`, `paintHome` at `:842-843`); no
`role="tab"`, `aria-selected`, or `aria-current`. A followed author becomes a non-interactive
`<span class="chip-following">Following</span>` (`app.js:627`) — no way to unfollow from the card
and nothing announced. `paintHome` replaces `#homeFeedArea` wholesale (`app.js:855`) with no
`aria-live` region and no focus restoration, so a tab switch or refresh is silent. Rows carry no
`id`/`aria-labelledby` pair; the abstract toggle is a `<details>` with a `::before` glyph and no
`aria-expanded` (native, acceptable) but the summary text "Abstract (from OpenAlex, CC0)" mixes
content with licence. Focus styles for the new chips/actions are not defined in the read ranges.

**Why it matters:** this is an invited research workspace used for real reading; silent content
swaps and unrecoverable follow states are ordinary, reportable defects.

**Recommendation:** tabs get `role="tablist"/"tab"`, `aria-selected`, and arrow-key movement (or
become plain links with `aria-current="page"`). Followed state becomes a toggle button
("Following ✓ — stop following"). Wrap `#homeFeedArea` in `aria-live="polite"` and move focus to
the new section header after a tab change. Give each row `id` and a heading `aria-labelledby`.

---

## 4. Visual direction — "Reading Room"

A private reading room, not a journal cover and not a dashboard. Rules carry the page; the only
bounded surface is a dialog or a floating layer.

### Palette (roles, not decoration)

| Role | Light | Dark | Use |
|---|---|---|---|
| Page | `#F4F0E6` | `#0E1614` | Warm paper; never pure white |
| Sheet | `#FFFCF5` | `#16211F` | Dialogs, popovers, citation panel only |
| Ink | `#16211F` | `#F2EEE3` | Titles, body |
| Secondary ink | `#43524E` | `#C3CEC9` | Authors, journal |
| Tertiary ink | `#6A7873` | `#9DABA6` | Dates, counts, folios |
| Rule | `#DCD4C2` | `#27332F` | Every separator |
| Rule strong | `#B7AC96` | `#3C4A45` | Section rules, focus-adjacent borders |
| Teal (evidence) | `#0E5A62` | `#6FC0C2` | Links, primary action, source labels |
| Coral (mark) | `#A8452A` | `#E79B79` | Marks, active nav rule, one per row at most |
| Ok / warn / bad | `#2F694F` / `#7A5410` / `#9E3B33` | unchanged hue, lifted | States only |

Rules: coral is never body text and never a background; paper is warm, not grey-blue; no gradients,
glass, glow or blobs. Verify ≥4.5:1 for every text pair before shipping (not measured here).

### Type roles (system-safe, zero external requests)

| Role | Family | Sizes |
|---|---|---|
| Editorial | `"Iowan Old Style","Palatino Linotype",Georgia,serif` | 44/28/22px titles, 17px abstract |
| Interface | `"Segoe UI Variable Text","Segoe UI",system-ui,sans-serif` | 13.5 body UI, 12.5 labels |
| Metadata | `"Cascadia Mono",Consolas,ui-monospace,monospace` | 11.5 dates, DOIs, folios, counts |

One serif only — the current Constantia/Cambria split (`style.css:1046` vs `:1552`) is the bug, not
a hierarchy. No display type above 44px inside the shell; no drop caps in feed rows.

### Spacing, borders, radius

- Scale: 4, 8, 12, 16, 24, 32, 48, 64. Row padding `20px 0`; section gap `32px`; rail module gap
  `24px`; filter bar height `40px`.
- Radius: `2px` controls, `2px` tags, `4px` floating layers, `0` rules and structural elements.
  Pills only for a real count badge.
- Borders: `1px solid var(--rule)` horizontal only; vertical rules only between the rail and the
  feed (`1px`), never around a row.
- Shadows: floating layers only. No hover lift, no card shadow, no left colour spine.

### Component specs

- **Feed row** (`article`): 3-slot layout — `96px` meta gutter (type in 10.5px caps 0.12em, date in
  mono 11.5, source initial) and a content column capped at `68ch`. Journal line 12.5px semibold
  UI; title 22px/1.22 serif, hover = teal + underline; authors 13.5px UI, truncating to 3 names +
  "et al."; abstract as a 3-line clamp with an `Abstract` toggle, preface in 15.5px serif/1.55;
  action row 12.5px UI, `DOI ↗ · Save · Cite · Open · Add to project`, separated by 12px, primary
  action teal text not a filled button. Hairline top rule; last row gets a bottom rule.
- **Section header**: `02 — For You` in 11px caps, 0.14em tracking, with the numeral in coral;
  right side one mono 11.5px provenance note; `1px` rule under; `32px` below. Exactly one per page.
- **Nav**: 208px fixed column, group labels `READ / PUBLISH / CHECK` in 10.5px caps, 24px icons,
  labels 13.5px. Active item = paper background + 2px coral rule on the left, no pill, no bold-only
  state. Hide completely below 900px behind the existing menu button (`index.html:19-21`).
- **Right-rail module**: hairline top rule, 10.5px caps title, max 3 items, one 11.5px muted line of
  provenance, no background, no shadow, no "View all" button (a text link with `→` instead).
  Two modules maximum; empty modules are not rendered at all.
- **Filter bar**: a single 40px row under the section header, native `<select>`/checkbox with real
  `<label>`s (window, type, open access, sort), a text "Clear" control, active-filter count in mono.
  Hairline bottom, no chips, no pill row.

### How this avoids the generic AI surface

No card grid, no hero gradient, no rainbow pills, no icon-in-a-circle feature blocks, no animated
entrances, no metric tiles with trend arrows, no "AI-powered" copy. Structure comes from rules,
indentation and a numbered folio, and every visible number is either counted from real data or
labelled unavailability.

### Where it diverges from the v2 prototype

1. **No cover/display register inside the shell.** DESIGN_V2's 76px front-door statement and drop
   caps (`DESIGN_V2.md:96-150`) belong to a landing page; a signed-in reading surface needs a 44px
   maximum and no drop caps in rows.
2. **Radius and rules:** v2 keeps 2px everywhere; here structural rules are 0 and radius survives
   only on controls and floating layers, so the page has no "sheet" feel at all.
3. **Coral demoted to a single mark per row** (the folio numeral and the active nav rule), where v2
   allows coral rules and larger marks across a page.
4. **Nav is a compact utility column with numbered sections,** not a masthead/folio arrangement;
   numbering moves into the section header instead.
5. **The ledger idea is applied to the feed itself** (gutter + measure) rather than to tables on
   separate pages, which is what the current Home lacks.

---

## 5. Wireframes

### Desktop (≥1200px)

```
+--------------------------------------------------------------------------------------+
|  [mark] Research Platform        [ Search title, author, DOI …  ]   [+ Add]   R      |
+-------------+------------------------------------------------------------------------+
| READ        |  02 — For You                        OpenAlex · 60 d · 20 works    (i)  |
|  01 Home  * |  --------------------------------------------------------------------  |
|  02 For You |  [Article]                                   [window ▾] [type ▾] [oa]   |
|  03 Saved   |  --------------------------------------------------------------------  |
|  04 Follow  |  ARTICLE  12 Dec 2026   JOURNAL OF …                                   |
| PUBLISH     |  Source-linked discovery for early-career researchers                  |
|  05 Papers  |  A. Researcher, B. Second, C. Third et al.                             |
|  06 Journals|  ▸ Abstract                                                            |
| CHECK       |  DOI ↗   Save   Cite   Open   Add to project                          |
|  07 Lit.    |  --------------------------------------------------------------------  |
|             |  REVIEW   09 Dec 2026   NATURE …                                       |
|             |  …                                                                     |
|  Invite-only|  --------------------------------------------------------------------  |
|  beta       |                                                                        |
|             +----------------------------------------------------+-------------------+
|             |                                                    | WHERE THIS COMES  |
|             |                                                    | OpenAlex (CC0)    |
|             |                                                    | 60-day window ·   |
|             |                                                    | cached 6 h  →     |
|             |                                                    | ----------------- |
|             |                                                    | YOUR DESK         |
|             |                                                    | 12 papers         |
|             |                                                    | 3 in review       |
+-------------+----------------------------------------------------+-------------------+
```

Legend — nav today: Home `#/home` ✔, Papers & submissions ✔, Documents ✔, Journal finder ✔,
Literature & integrity ✔, Portfolio ✔ (exists under the "Publish" group). Future: For You (this
surface, not yet a nav item), Saved library `[future]`, Projects/Collections `[future]`.
Unavailable: Notifications, Messages (exist as disabled icon buttons, `index.html:58-70`),
Command Center (`index.html:105`) — remove, not "future".

### Mobile (~360px)

```
+--------------------------------------+
| =   Research Platform        [+]   R |
+--------------------------------------+
|  Research Home            [hidden]   |
|  02 — For You                   (i)  |
|  ----------------------------------  |
|  [This week ▾] [Type ▾] [OA]         |
|  ----------------------------------  |
|  ARTICLE · 12 Dec 2026               |
|  JOURNAL OF …                        |
|  Source-linked discovery for         |
|  early-career researchers            |
|  A. Researcher, B. Second et al.     |
|  ▸ Abstract                          |
|  DOI ↗   Save   Cite   More ⋯        |
|  ----------------------------------  |
|  REVIEW · 09 Dec 2026                |
|  …                                   |
|  ----------------------------------  |
|  [ Desk ▾ ]  (collapsed: 12 papers,  |
|    3 in review, source note)         |
+--------------------------------------+
|  Home   For You   Saved   Papers     |   <- one row, text + 20px icon
+--------------------------------------+
```

Legend — mobile today: hamburger menu ✔, `<h1>`-equivalent page title ✔, tabs ✔, rows ✔.
Future: bottom bar (replaces the 6-item drawer), Saved, filter sheet. Rail: only the collapsed
"Desk" strip below the first three rows — not four stacked modules as today
(`style.css:1146-1148`).

---

## 6. Open questions

1. **Product name.** "Research Platform" is a placeholder; what is the visible brand, and does it
   need a wordmark or is a typographic mark (rule + monogram) enough?
2. **What is "For You" actually?** Today the tab means "Latest in my field" (`homefeed.py:224-298`).
   Does For You include follows, saved topics and citations-by-followed-authors, or stay a single
   ranked recent-works list? The nav scope depends on the answer.
3. **Is there an in-product record page?** "Open" and "Cite" need a destination. If records stay
   external, the row must say so; if an internal record view is planned, it becomes a Phase 1
   dependency.
4. **Citation counts.** Keep OpenAlex citation counts at all, and if so where — record page only,
   with the "not an impact factor" caveat? Removing them is the cheapest honesty win.
5. **Follows vs. saved searches.** The rail suggests researchers; should it also suggest topics
   (saved queries), which would explain the feed's personalisation better than author chips?
6. **Where do private manuscripts surface?** Deadlines currently sit in the Home rail
   (`app.js:795-800`). Should private work appear on a browsing surface at all, or only on the
   desk/portfolio pages?
7. **Density and default theme.** One density (comfortable) or a user toggle? Warm paper as the
   default light theme, dark staying tide-dark (`DESIGN_V2.md:105-121`)?

---

## Handoff

**Files read** (only the ranges requested, plus three small verification windows):
- `research_hub/static/index.html` — full (147 lines).
- `research_hub/static/app.js` — 589-885 (feed state, cards, Latest/Following, right rail, paint),
  998-1032 (home render). Verification window 826-885 included above.
- `research_hub/static/style.css` — 1032-1071, 1242-1295; verification windows 626-641, 1140-1151,
  1544-1573, 1714-1727.
- `research_hub/homefeed.py` — 1-45, 179-298.
- `design/freebuff-ui/DESIGN_V2.md` — 49-150.
- `docs/design/FREEBUFF_UI_REVIEW.md` — **does not exist in this worktree**; `docs/design/`
  contains only `DESIGN_DIRECTIONS.md`. Noted, not reconstructed.

**Files written:** `.handoff/FREEBUFF_REVIEW.md` (this file) only.

**Commands run:** `glob docs/design/*.md`; `code_search` for `HAXNO`, `Command Center`,
`127.0.0.1:8501`, `Research home`, `.home-grid`/`.home-rail`/`#homeFeedArea`, and the feed
action/label strings, to confirm which cascade block wins and to get exact line numbers. No build,
test or server command was run.

**Limitations:**
- The app was **not rendered**; no browser is available in this environment and no screenshots
  were taken. Every visual claim is from CSS/markup reading, not from looking at pixels.
- Stylesheet cascade order was inferred from file order (later duplicate selectors win at equal
  specificity); specificity conflicts beyond that were not computed exhaustively.
- Dark theme was not read (outside the permitted ranges), so its token completeness is unverified.
- Server-side per-user scoping of `/api/summary`, `/api/feed` and `/api/feed/following` was not
  inspected; the privacy assessment covers what the DOM renders, not endpoint authorisation.
- Contrast ratios quoted as targets, not measurements.
