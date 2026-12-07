# HAXNO Research Hub — UI prototype ("The Margin")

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

## File map

| Path | What it is |
|---|---|
| `prototype/index.html` | Markup for all nine screens, the rail, the demo strip. |
| `prototype/assets/tokens.css` | Colour, spacing and type tokens. |
| `prototype/assets/app.css` | Components, layout, breakpoints, reduced motion. |
| `prototype/assets/app.js` | Hash router, filters, theme/density, rail, toast. |
| `../CONCEPT.md` | Direction, screens, interaction model, honesty rules. |
| `../RESEARCH.md` | Standards, verification performed, known unknowns. |

## What works

- Hash routing across the nine screens, with sign-in as its own full-page layout.
- A demo sign-in that reaches the shell.
- Ledger filters and segmented controls.
- Theme and density switching.
- The integrity display toggle.
- The mobile rail, with scrim, Escape-to-close and a focus trap.
- A toast for controls that are deliberately inert.

## Deliberately inert

Exports, add/edit actions, provider connections, destructive actions and account creation
do nothing but explain themselves. Nothing is sent anywhere.

## Keyboard and layout

Tab order follows the page. The skip link jumps to the main content. Escape closes the
mobile rail and returns focus to the menu button. The prototype was rendered at 360, 768,
1024 and 1440 px; at narrow widths the rail becomes a drawer and the ledger columns reduce.

## Data honesty

Every record on screen is sample data. There are no real DOIs, citation counts, impact
factors or users. Fit scores are labelled heuristic estimates. Documents never leave the
machine; nothing is uploaded.

## Known limitations

- No backend, no persistence: a reload resets everything.
- The final layout was rendered headlessly at 360, 768, 1024 and 1440 px by the project
  harness, not by Freebuff; no physical-device or screen-reader test was run.

Owned by the HAXNO project owner. Status: prototype for comparison, version 0.10.0 line.
