# The Margin — concept

## Direction

**The Margin** treats the workspace like a working notebook:

- **A rail as the index.** The left rail is the table of contents of the work, not a
  decorative sidebar. Each entry is one place to go, with counts only where counts are
  honest.
- **A ledger as the record.** Papers, venues and the submission pack are rows in a ledger:
  aligned columns, calm rules, nothing hidden behind cards-within-cards.
- **A provenance margin as the source-and-state column.** Every row keeps a narrow margin
  that shows where the record came from and how far it can be trusted. Source and state are
  never implied by colour alone; they are written out.

## Product

**HAXNO Research Hub** — an invite-only, local-first research workflow for one researcher
or a very small team. It is designed for a free-tier beta: no paid service is assumed, but
free-tier limits apply and usage is not unlimited.

## Jobs to be done

1. Decide what needs attention today without re-reading everything.
2. Keep every record's source and state visible while working.
3. Prepare a submission pack without uploading the manuscript.

## The nine screens

| Route | Purpose |
|---|---|
| `#signin` | Full-page sign-in for an invite-only workspace; demo credentials only. |
| `#home` | What needs attention: due soon, unresolved checks, the next action. |
| `#papers` | The paper ledger with source and state in the margin. |
| `#paper-detail` | One record, its provenance margin, and its open checks. |
| `#journals` | Venue ledger with fit shown as a labelled heuristic estimate. |
| `#integrity` | Literature and integrity checks; missing data reads `unavailable`. |
| `#submission` | Assembling a submission pack locally; no upload, no auto-submit. |
| `#portfolio` | The researcher's profile and record of outputs. |
| `#settings` | Theme, density, integrity display, and local-workspace state. |

## Interaction model

- A hash router switches screens; the URL is the state.
- Sign-in is a full-page layout; the other eight screens render inside the shell.
- Filters and segmented controls narrow the ledger without leaving the route.
- Theme and density are display controls, applied live.
- Below the narrow breakpoint the rail becomes a drawer with a scrim; Escape closes it and
  focus is trapped inside until it closes, then returned to the menu button.

## Honesty rules

- Demo rows carry a visible `DEMO` label and a demo strip; sample records are never
  presented as real.
- Unknown data is written `unavailable` — never blank and never guessed.
- Fit scores are labelled **heuristic estimates**, not acceptance probabilities.
- No fabricated DOIs, citation counts, impact factors or journal acceptance.
- No manuscript upload; documents stay on the machine.
- No automatic submission, ever.

## Palette

| Role | Hex |
|---|---|
| tide | `#15313A` |
| teal | `#0F626B` |
| coral | `#C76B4D` |
| parchment | `#F7F4EE` |

## Assumptions made without asking

- The nine screens in the brief are the whole app; no extra routes were added.
- The workspace is single-user in the prototype, so no sharing or roles are shown.
- "Local" means a loopback server; the prototype has no backend at all.
- Density is a display preference, not a saved account setting.
- Invite-only is stated in copy; it is not enforced anywhere in a prototype.

## Status

Exploration only. Not integrated with `research_hub/`, not user-tested, not
production-ready, and not a specification for the live app.

`docs/design/DESIGN_DIRECTIONS.md` recommends the **Atlas** direction. The Margin is a
separate option offered so the owner can compare the two; it is not a replacement for that
recommendation.

## v2 addendum — The Private Edition (current prototype)

The second design pass keeps the product invariant and raises the craft bar. The new brief's
researcher spotlights, community highlights and public profiles are **not built**: they would
require lifting the invite-only, no-public-profile and no-fabricated-user rules. Applying that
brief to the private product is a scope decision recorded in `DESIGN_V2.md`, not a quiet
expansion of the app.

What changed from The Margin:

- **Scope:** no public directory, feed, testimonials or invented community. The nine routes
  and the private jobs remain.
- **Composition:** panel monoculture gives way to mastheads, open sections, ruled lists,
  ledgers, margins and a small number of bounded sheets. Each screen has its own opening.
- **Type:** Georgia carries editorial structure, Segoe UI Variable carries the interface and
  Cascadia Mono carries metadata. No external fonts.
- **Honesty:** one sample-edition band and precise `unavailable` states replace repeated
  `DEMO - NOT REAL` stamps. Fit remains a labelled heuristic estimate.
- **Interaction:** search, filters, sorting, empty states, CSV export, copy, download, print,
  checklist progress, theme/density persistence and the mobile focus trap are functional. The
  few unavailable actions are disabled and explain why.
- **Name:** the working title for this pass is **The Private Edition**; it is still a design
  exploration, not a brand decision.

The v1 `#signin`, `#home`, `#papers`, `#paper-detail`, `#journals`, `#integrity`, `#submission`,
`#portfolio` and `#settings` routes are unchanged. `DESIGN_V2.md` is the authoritative record
of v2 decisions and limitations.
