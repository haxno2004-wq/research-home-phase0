# The Private Edition — v2 design decisions

Status: design exploration, not integrated, not user-tested. This document records the
decisions behind the v2 prototype in `prototype/`. It does not replace the v1 notes in
`CONCEPT.md`, `RESEARCH.md` and `README.md`; it explains what changed and why.

## 1. Scope resolution

The new brief asks for researcher spotlights, community highlights, public profiles and a
discovery network. Those surfaces conflict with the product rules already in force:

- the workspace is invite-only;
- there are no public profiles, followers, likes, comments or posting;
- no researcher, paper, DOI, metric or testimonial may be invented;
- the beta has zero spend.

A public directory would require lifting those rules and fabricating users to fill it. That
is a product-scope decision for the owner, not a visual layer. **v2 therefore applies the
craft bar to the private product**: an editorial invite-only front door and a working desk.
No fake spotlights, no public directory, no community feed, no invented metrics.

If public surfaces are approved later, they should be designed as a separate product with
real people and a real moderation/privacy model. They are not represented here.

## 2. What v1 got right, and what fails the new bar

**Right:** the serif voice, the ledger, the provenance margin, the restrained palette, and
the refusal to invent data. The sign-in page is the strongest composition in v1.

**Fails the new bar:**

1. **Panel monoculture.** Nearly every section is the same rounded, bordered `.panel` with a
   head and body. Nine screens contain more than twenty of them. That is the "repetitive
   rounded cards" failure in parchment rather than purple.
2. **Repeated page openings.** Eight screens use the same eyebrow → large serif title →
   lede → right-aligned actions → rule sequence. The pages do not feel individually composed.
3. **Timid colour.** Coral is a dot, teal is a button, tide is only the rail. There is no
   field of colour to anchor a page or mark an edition.
4. **Decorative serif scale.** The serif appears at page-title and panel-title sizes only. It
   is a skin on a dashboard rather than the structure of the page.
5. **Disclaimer noise.** `DEMO - NOT REAL` is stamped on nearly every panel, row and note.
   Repeating a warning weakens it. One confident sample-edition band and precise
   `unavailable` states are stronger.
6. **Thin interaction.** Year and field segmented controls do not filter; sorting does not
   exist; filters have no empty state; several primary buttons are inert. The brief's "no
   dead controls" rule is not met.
7. **The ledger is one component among many.** It should be the spine of the product.

## 3. Direction: The Private Edition

**A private journal, set on a working desk.**

- **Edition:** mastheads, folios, running heads, hairline rules, margins, section numbers.
  These devices carry information — where you are, what section this is, what is missing —
  rather than decorating a page.
- **Desk:** ledgers, agendas, provenance, state, comparison. The product is a place to
  decide what needs attention, not a marketing surface.

The result should read as a scholarly publication that happens to be a working tool, not a
SaaS dashboard wearing a serif.

### Design principles

1. **Edition, not dashboard.** Every page opens like a section of a journal, with its own
   masthead and reading order. Boxes are the exception, not the default.
2. **The ledger is the spine.** Tables, ruled lists and margin notes carry the product. A
   bounded sheet is reserved for the one thing that needs emphasis.
3. **Colour as punctuation.** Parchment is the page; tide is the cover; teal is evidence;
   coral is the editor's mark. One field of tide per page at most.
4. **Type does the work.** A real scale, tight display leading, generous body leading, a
   66–72ch measure, and metadata that looks like metadata.
5. **Honesty is composed, not stamped.** One sample-edition band, precise `unavailable`
   states, no repeated disclaimers, no fake metrics.
6. **Every visible control either works or says why not.** Search, filter, sort, select,
   copy, download, print, theme, density and checklist state are functional. The few
   unavailable controls are explicit and rare.
7. **Asymmetry with purpose.** 7/5, 8/4 and 5/7 grids; a margin for provenance and notes;
   no identical three-column card grids.
8. **Motion is feedback, not theatre.** 120–180 ms hover and focus transitions. No entrance
   animations. Reduced motion is respected.

## 4. Typography

| Role | Face | Use |
|---|---|---|
| Display / editorial | Georgia, "Iowan Old Style", "Palatino Linotype", serif | Page titles, record titles, lead statements, abstract, pull quotes |
| Interface | "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif | Navigation, controls, tables, labels, body UI text |
| Metadata | "Cascadia Mono", Consolas, ui-monospace, monospace | Folios, dates, identifiers, counts, source notes, code |

The brief suggested Inter, Manrope and IBM Plex Mono. They were considered and not adopted:
the prototype must make **zero external requests**, has no font budget, and Georgia gives a
scholarly voice that Manrope or Inter would flatten into the SaaS register the brief is
trying to escape. The token file isolates the families, so a licensed or vendored OFL face
can replace them later without touching layout. The Windows-only wordmark fallback remains a
known limitation; it is not resolved here.

### Scale

| Token | Size | Leading | Use |
|---|---|---|---|
| `--text-display` | `clamp(44px, 6vw, 76px)` | 0.98 | Front-door statement; at most one per page |
| `--text-3xl` | `clamp(36px, 4.6vw, 54px)` | 1.02 | Record title, index page title |
| `--text-2xl` | `clamp(28px, 3.2vw, 38px)` | 1.08 | Section opener |
| `--text-xl` | `clamp(22px, 2.2vw, 28px)` | 1.18 | Subsection |
| `--text-lg` | `20px` | 1.3 | Lead paragraph, large UI |
| `--text-md` | `17px` | 1.5 | Lede, abstract |
| `--text-base` | `15.5px` | 1.62 | Body |
| `--text-sm` | `13.5px` | 1.5 | UI, table cells |
| `--text-xs` | `12px` | 1.45 | Secondary metadata |
| `--text-2xs` | `10.5px` | 1.4 | Caps labels, folios, table heads |

Rules:

- Display sizes appear once per page. Section titles do not compete with the page title.
- Headings use `text-wrap: balance`; paragraphs use `text-wrap: pretty`.
- Counts use old-style figures; tables use tabular figures.
- Caps labels use `0.12em` tracking, never long uppercase sentences.
- Drop caps appear only on the record abstract and the front-door statement, and are removed
  below 600 px.
- No body text below 12 px. No all-caps body copy.

## 5. Colour and surfaces

The palette is fixed by the product: tide `#15313A`, teal `#0F626B`, coral `#C76B4D`,
parchment `#F7F4EE`.

| Role | Light | Dark | Notes |
|---|---|---|---|
| Page | parchment `#F7F4EE` | `#0B191E` | Warm paper, not white |
| Sheet | `#FFFDF8` | `#122830` | Only where a surface must be bounded |
| Ink | tide `#15313A` | `#F3F0E8` | 12:1+ on page |
| Secondary ink | `#3D545A` | `#C6D2CF` | 7:1+ |
| Tertiary ink | `#55696D` | `#A6B6B3` | 4.9:1+; smallest text only |
| Rule | `#D8CEBC` | `#274650` | Hairlines |
| Tide field | `#15313A` | `#07151A` | Cover, record hero |
| Teal | `#0F626B` | `#6FC6C9` | Evidence, links, primary action |
| Coral | `#C76B4D` | `#E79B79` | Editor's mark: rules, active states, large accents |
| Coral ink | `#98431F` | `#F1AC8B` | Coral text that must pass contrast |
| Focus | `#B4552F` | `#F0A57C` | 2 px ring, 2 px offset |

Rules:

- Coral text on parchment is only `--coral-ink`; `--coral` is for rules, dots and large
  display marks. Coral on tide is only for large marks or the lighter on-tide accent.
- No gradients, glow borders, glassmorphism, blobs or animated backgrounds.
- Surfaces are built from rules first. A sheet is a deliberate exception: a form, a dialog,
  a floating layer. Cards are not a layout system.
- Radius is 2 px for controls and tags; 0–2 px for sheets; 4 px for floating layers. Pills
  are reserved for small counts, not every label.
- Shadows appear only on the mobile rail, toast and any floating layer.

## 6. Grid and spacing

- 12-column grid, `max-width: 1320px`, `gap: clamp(16px, 2.6vw, 32px)`.
- Page padding: `clamp(18px, 4vw, 48px)`.
- Asymmetry: home 7/5, record 8/4, journals 5/7, portfolio 4/8, submission 7/5, settings 8/4.
- Breakpoints: 1200, 1024, 900, 768, 600, 400. Tested at 360, 768, 1024 and 1440.
- Section rhythm: 48–64 px between major sections; 24–32 px within.
- Spacing scale: 4, 8, 12, 16, 24, 32, 48, 64, 80, 96.
- No section is a three-column grid of identical cards. Where three items appear, they are
  a ruled list or a single row of labelled facts.

## 7. Components

- **Band** — a slim sample-edition strip at the top of the shell. One per app, not per page.
- **Rail** — a table of contents with section numbers, labels and honest counts. Icon rail at
  1024, drawer at 900 and below.
- **Topbar** — solid, not glassy: current section, search, theme toggle, sample marker.
- **Masthead** — three variants: index (title + aside index), record (tide field), compact
  (settings/integrity). Each page composes its own opening.
- **Section** — number, title, hairline rule, optional meta. No box.
- **Sheet** — the bounded exception: form, summary, floating layer.
- **Ledger** — the spine. Sortable heads, row hover, honest states, empty row, CSV export.
- **Rule list** — agenda, pipeline, provider rows, settings rows. Hairlines, not cards.
- **Margin / provenance** — sticky source-and-state column on the record page; margin notes
  on home and portfolio.
- **State / source / tag** — text-first, with a small square or dot. Colour never carries the
  meaning alone.
- **Buttons** — primary tide, secondary rule, quiet text, link. 24–44 px targets, most
  36–44 px. No pill buttons.
- **Fields** — label above, 1 px rule, 2 px focus ring, no floating labels.
- **Choice** — a squared segmented control with a 2 px bottom rule on the active item, not a
  filled pill group.
- **Scale / meter** — a 10-segment ruler for fit estimates; text label always present.
- **Empty state** — a ruled block with a short explanation and one useful action. No dashed
  rounded box.
- **Toast** — bottom-right, top rule, mono label, 5 s. Announces prototype-only actions.
- **Print** — the record and dossier print without chrome.

## 8. Page-by-page intent

### Front door (`#signin`)

- A journal cover, not a login template: 58/42 split, tide field left, parchment form right.
- The statement is meaningful and paired with three facts: local documents, unknown shown as
  unknown, estimates labelled.
- A small specimen record in the tide field shows the product's provenance idea before sign-in.
- The form is short: email, password, one demo note, one invite-only note. No fake SSO.

### Desk (`#home`)

- Opens with a dateline and a 7/5 masthead: the decision, then a compact count ledger.
- The lead decision is a single tide block with a coral rule, due date, title and one link.
- Agenda is a ruled list, not a panel; the pipeline is a horizontal band of six stages.
- A slim legend explains sample, unavailable and estimate states once.
- Actions are navigational: open papers, review shortlist, search the library.

### Library (`#papers`)

- A library masthead with a source index on the right (Crossref, OpenAlex, Manual,
  unavailable), derived from the visible sample rows.
- Filter bar: search, source, status, year, sort, clear. All functional.
- Ledger: sortable title/year, row hover, title link, state text, honest footer, CSV export.
- Empty state when filters match nothing, with a clear-filters action and a live count.

### Record (`#paper-detail`)

- A tide record hero: folio, title, byline, year/source/state, copy/download/print actions.
- 8/4 body: abstract with a drop cap, methods note, record metadata, chronology, related
  research (honestly unavailable), and a sample citation block.
- The provenance margin stays sticky: field, value, source, coverage.
- Copy citation and download JSON are real local actions; print uses the browser.

### Shortlist (`#journals`)

- A 5/7 comparison desk: candidate index left, selected candidate right.
- The index is a ruled list, not four identical cards. Selection is keyboard accessible.
- The detail pane shows scope, the 10-segment fit estimate, what is known and what is not.
- Search and estimate filter are functional; CSV export is local.

### Check (`#integrity`)

- A compact masthead with a Discover/Overlap choice.
- Discover: local filtering of three sample results, source filter, empty state, and a clear
  statement that no external request is made.
- Overlap: an honest empty state; upload is explicitly unavailable; a three-step explanation
  of the intended local-only method. No percentage, no verdict.

### Pack (`#submission`)

- A 7/5 checklist and summary. Custom checkboxes; readiness count and 10-segment scale update
  live; the unavailable fee item is disabled and counted separately.
- The cover letter is a typeset draft with mono placeholders and a coral rule.
- Export Markdown/JSON are local downloads. There is no "mark ready" button because the pack
  cannot be complete while one item is unavailable.

### Dossier (`#portfolio`)

- A 4/8 private dossier: identity and completeness left, works and interests right.
- Experience, collaborations and achievements are present as honest empty states, not
  invented achievements. No public profile, followers or likes.
- Export Markdown and print are local actions.

### Controls (`#settings`)

- A numbered settings sheet, not a 2×2 card grid: appearance, providers, health, data.
- Theme (light/dark/system) and density persist in `localStorage`; the system option follows
  the OS. Reset clears the prototype's local preferences.
- Providers and health show unknown/unavailable honestly. Delete data is disabled with an
  explanation. No provider is reported as connected.

## 9. Functional inventory

**Works in the prototype**

- Hash routing across nine screens; sign-in demo reaches the shell.
- Topbar search: Enter opens the library with the query; `/` focuses search.
- Papers: search, source, status, year, sort, clear, live count, empty state, CSV export.
- Record: copy citation, download JSON, print.
- Journals: candidate selection, search, estimate filter, CSV export.
- Integrity: Discover/Overlap switch; local filtering of sample results; source filter.
- Submission: checklist toggles, live progress, Markdown/JSON export.
- Portfolio: Markdown export, print.
- Settings: theme/density with persistence, system theme, reset.
- Mobile rail: scrim, Escape, focus trap, focus return.
- Toasts for demo-only actions. Reduced-motion, forced-colors and print rules are present;
  reduced motion, forced colors and printed output were not visually proofed.

**Deliberately unavailable**

- Account creation, real authentication, backend persistence.
- Provider connections, OpenAlex key, ORCID.
- Manuscript upload and overlap checking.
- Add/edit/delete records; delete workspace data.
- Public profiles, follows, likes, comments, posting.

Each unavailable control is disabled or absent and explains why. Nothing reports a success
that did not happen. Downloads contain sample data and are written locally by the browser.
Copy citation copies a sample citation. The checklist is session-only and resets on reload.

## 10. Honesty rules

- One sample-edition band in the shell and one sample marker per page. No repeated
  `DEMO - NOT REAL` stamps on every row.
- Missing values read `unavailable`; nothing is estimated silently.
- Fit scores are labelled heuristic estimates, not acceptance probabilities.
- No fabricated DOIs, citation counts, impact factors, h-index, altmetrics or acceptance.
- No invented researchers, testimonials, community members or activity.
- Documents never leave the machine; only public identifiers would be sent to Crossref,
  OpenAlex or ORCID.
- Submission is never automated. The hub prepares a pack; a person submits it.
- The prototype makes no external requests.

## 11. Accessibility and verification

Target: WCAG 2.2 AA by construction.

- Landmarks, one visible `main`, one `h1` per screen, ordered headings.
- Skip link; focus moves to the screen on route change; route title announced politely.
- Visible 2 px focus rings, including on the tide field.
- Table captions, scoped heads, sortable headers with `aria-sort`, live result counts.
- Keyboard-operable candidate selection, checklist, theme/density and drawer.
- All controls meet the 24 px WCAG 2.2 AA target minimum; most are 36–44 px. The smallest are
  inline links and sortable table headers. No horizontal overflow.
- Colour is never the only carrier of state; text labels accompany every dot.
- Reduced-motion, forced-colors and print rules exist but were not visually proofed.

Verification performed for this pass: 53 headless Microsoft Edge render jobs at 360, 768, 1024
and 1440 px, light and dark, plus state captures; 13 interaction jobs with 176 assertions. The
render audit found one visible screen per route, one `main` and one `h1`, no unnamed controls,
no console errors, no external requests, no bad responses, no horizontal overflow, no target
below 24 px and no contrast failures. The interaction suite exercised filters, sorting, empty
states, CSV contents, clipboard, downloads, print calls, checklist progress, theme/density
persistence and reset, topbar search, the `/` shortcut, history, the mobile focus trap and
route scroll resets. All 176 assertions passed. No screen-reader or physical-device test was
run; reduced motion, forced colors and printed output were not proofed. See `RESEARCH.md` for
the standing limitations.

## 12. What this is not

Not integrated with `research_hub/`, not a specification for the live app, not user-tested,
not production-ready, and not a substitute for the owner's scope decision on public surfaces.
