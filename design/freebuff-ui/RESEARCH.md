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
