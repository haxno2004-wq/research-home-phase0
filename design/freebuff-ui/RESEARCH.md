# The Margin — research and verification

## What informed the work

- **The prototype's nine hash routes**, which fixed the information architecture:
  `#signin`, `#home`, `#papers`, `#paper-detail`, `#journals`, `#integrity`, `#submission`,
  `#portfolio`, `#settings`.
- **The existing token-and-component approach**: design values live in one token file, one
  stylesheet holds the blocks, and behaviour lives in one script. The prototype keeps that
  split rather than introducing a framework.
- **The product constraints in the brief**: free-tier hosting, stdlib-first code, loopback
  only, privacy of documents, no submission automation, and honesty about unknown data.

## Standards applied

- **WCAG 2.2 contrast method**, using sRGB relative luminance for text and UI colour pairs.
- Visible focus rings, a skip link to the main content, and a keyboard order that follows
  the visual order.
- Escape closes the mobile rail; focus moves into it on open and returns on close.
- A `prefers-reduced-motion` block suppresses transitions for users who ask for it.

No automated axe or Lighthouse audit was run, and no screen-reader test was performed.
These standards were applied by construction and by CSS review, not certified by a tool.

## Verification performed

The final prototype was rendered in headless Microsoft Edge over CDP at **360, 768, 1024
and 1440 px**, after the final fixes. The checks recorded were:

- one visible screen per route;
- one `main` landmark per screen;
- no horizontal page overflow at any width;
- no unnamed controls;
- no console errors;
- no external network requests;
- scroll position zero on load.

Freebuff itself could not launch a browser in this environment; the project harness
performed these renders and reported the results above.

## What was not done

- No user interviews.
- No analytics, no A/B test, no external web research.
- No real data of any kind.
- No performance or load test.
- No reduced-motion emulation (the CSS exists; it was not exercised in a render).

## Known unknowns

- Screen-reader announcements, especially for route changes and the toast.
- Physical iOS and Android behaviour, including soft-keyboard and safe-area effects.
- Firefox and Safari rendering and event differences.
- Behaviour once a real backend, auth and persistence replace the demo state.

## v2 verification addendum

The v2 prototype was rendered and exercised with the project's headless Microsoft Edge/CDP
harness. The pass was broader than v1 and checked behaviour, not only layout.

**Render matrix — 53 jobs.** All eight working screens at 360, 768, 1024 and 1440 px in light;
all eight in dark at 1440; dark desk and record at 360; the front door at four widths in light
plus 1440 in dark; and six state captures (overlap panel, papers empty, papers filtered,
journals empty, submission 6/6, mobile rail open). Every job recorded zero console errors,
zero exceptions, zero external requests and zero bad responses. Each route had one visible
screen, one `main` and one `h1`; no horizontal overflow; no target below 24 px; no contrast
failures; `scrollY` at the top on load.

**Interaction matrix — 13 jobs, 176 assertions.** Search, source/state/year filters, sorting by
control and by table header, clear and empty states, CSV filename/BOM/row set, journal
selection and filtering, integrity source filtering and panel switching, checklist progress
including the disabled fee item, Markdown/JSON contents, clipboard copy, record JSON, print
calls (stubbed), theme/density persistence across a reload and reset, topbar search, the `/`
shortcut, deep-link sign-in, lock, history back/forward, skip link, mobile rail focus trap and
route scroll resets. All 176 assertions passed after fixes.

**Fixes made during verification.** Route changes now force an instant top reset even when a
smooth scroll is in flight; the global smooth-scroll rule was removed. The rail lock glyph was
given explicit `fill: none` and `stroke: currentColor`. Tablet/mobile defects fixed earlier
included masthead action overflow at 399 px, band truncation, breadcrumb truncation, record
action stacking, legend/sample-tag stretching and provider name/description collisions.

**Still not tested.** No screen-reader, physical-device, Firefox/Safari, reduced-motion
emulation or forced-colors proof. Print styles were called but not visually proofed. The
target-size result is the WCAG 2.2 AA 24 px minimum, not the 44 px enhanced guideline. No
performance or load test was run. All data remains fictional sample data; no external index,
provider or upload path was contacted.
