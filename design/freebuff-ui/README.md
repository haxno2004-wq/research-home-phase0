# HAXNO Research Hub — v2 UI prototype ("The Private Edition")

A static, self-contained UI exploration of HAXNO Research Hub: an invite-only, local-first
research workflow. **Exploration only** — not integrated, not user-tested, not
production-ready.

## Open it locally

```bash
cd design/freebuff-ui/prototype
python -m http.server 8000
```

Then open the local address it prints (loopback only). No build step, no dependencies, no
external assets — the page works from the files on disk.

## What this version is

v2 applies the design-quality brief to the **private** product. The brief also asks for
researcher spotlights, community highlights and public profiles; those surfaces conflict with
the invite-only, no-public-profile, no-fabricated-user rules and are not represented. They
would require an explicit product-scope decision and real people.

The v1 prototype ("The Margin") remains in git history and in the v1 sections of
`CONCEPT.md` and `RESEARCH.md`. `DESIGN_V2.md` records what changed, why, and what remains
unavailable.

## File map

| Path | What it is |
|---|---|
| `prototype/index.html` | Markup for all nine screens, the rail, the sample band. |
| `prototype/assets/tokens.css` | Colour, type, spacing, density and dark-theme tokens. |
| `prototype/assets/app.css` | Components, layouts, breakpoints, dark/print/reduced-motion rules. |
| `prototype/assets/app.js` | Hash router, filters, exports, theme/density, rail, record actions. |
| `DESIGN_V2.md` | v2 scope, design decisions, page intent, functional and honesty inventory. |
| `CONCEPT.md` | v1 concept, with a v2 addendum. |
| `RESEARCH.md` | Standards and verification, with a v2 addendum. |

## What works

- Hash routing across the nine screens, with `history.pushState`, back/forward and popstate.
- A demo sign-in that reaches the shell, and a lock action that returns to the front door.
- Topbar search: Enter opens the library with the query; `/` focuses the search field.
- Papers: search, source, state, year, sort, clear, live count, empty state, CSV export.
- Record: copy citation, download JSON, print, back to the library.
- Journals: candidate selection, search, estimate filter, CSV export.
- Integrity: Discover/Overlap switch; local filtering of sample results; source filter.
- Submission: checklist toggles, live progress, Markdown and JSON export.
- Portfolio: Markdown export and print.
- Theme (light/dark/system) and density, persisted in this browser; reset clears the keys.
- The mobile rail, with scrim, Escape-to-close, focus trap and focus return.
- Route announcements, a working skip link, visible focus, reduced-motion rules.

## Deliberately unavailable

Real authentication, backend persistence, provider connections, an OpenAlex key, ORCID,
manuscript upload, overlap checking, add/edit/delete records, delete-workspace-data and public
profiles. Each is disabled or absent with an explanation; no control reports a success that
did not happen.

The prototype makes **no external requests**. Downloads contain sample data and are written
locally by the browser. The checklist is session-only and resets on reload. No submission is
automated.

## Keyboard and layout

Tab order follows the page. The skip link moves focus to `#view` without changing the route.
Escape closes the mobile rail and returns focus to the menu button. The prototype was rendered
at 360, 768, 1024 and 1440 px in light and dark; at narrow widths the rail becomes a drawer and
ledger columns reduce. All controls meet the 24 px WCAG 2.2 AA target minimum; most buttons are
36–44 px, with inline links and sortable table headers at the smaller end.

## Data honesty

Every record on screen is sample data. There are no real DOIs, citation counts, impact factors,
h-indexes or users. Fit scores are labelled heuristic estimates, not acceptance probabilities.
Documents never leave the machine; nothing is uploaded. Crossref and OpenAlex are the only
external indexes named.

## Verification performed

- 53 headless Edge render jobs: all eight app screens at 360/768/1024/1440 px in light, all
  eight in dark at 1440, dark desk/record at 360, four front-door widths plus dark, and six
  interaction states. Zero console errors, exceptions, external requests or bad responses;
  one visible screen and one `h1` per route; no horizontal overflow; no target below 24 px;
  no contrast failures.
- 13 headless interaction jobs with 176 assertions: filters, sorting, empty states, CSV
  contents, clipboard, downloads, print calls, checklist progress, theme/density persistence
  and reset, topbar search, `/` shortcut, deep links, history, mobile rail focus trap and
  route scroll resets.

No screen-reader, physical-device, Firefox/Safari, reduced-motion emulation or forced-colors
test was run. Print styles exist but were not visually proofed.

## Known limitations

- No backend and no record persistence. Theme and density are the only stored preferences.
- The wordmark depends on Windows-only `Bahnschrift`, falling back to Segoe UI and Arial.
- The front door still uses a demo form; no credentials are checked.
- This is a comparison prototype, not an approved integration with `research_hub/`.

Owned by the HAXNO project owner. Status: prototype for comparison, v2.0.
