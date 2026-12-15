---
name: Editorial frontend
description: Implement editorial research interfaces with semantic HTML, disciplined CSS layers, responsive behaviour and honest UI states.
---

# Editorial frontend

Use when implementing an approved research-product interface. Confirm the stack,
component contract and allowed files before editing.

## Before coding

- Read the approved design tokens and component/API contracts; do not invent a second
  design system or a new data shape.
- For the existing Research Hub the stack is vanilla HTML/CSS/JS in `research_hub/static/`.
  Do not convert it to React/TypeScript in Phase 0.5 or without owner approval.
- Work in the named isolated worktree/branch. Run `git status` first.
- If the contract lacks an empty/error/permission state, stop and ask for the contract.

## Implementation rules

1. **Semantic structure:** landmarks, one `h1`, real buttons/links, lists, labelled
   controls. A clickable `div` is not a control.
2. **One CSS layer per component.** Put tokens in one `:root`, component rules once,
   and responsive rules at explicit breakpoints. Delete superseded overrides; do not
   append a third layer to win a cascade fight.
3. **Editorial rhythm:** restrained surfaces, hairline rules, serif publication titles,
   sans controls. No gradients, glass, glow or coloured shadows.
4. **States:** loading, empty, error, unavailable, saved and permission-denied are
   designed states. No fabricated data and no dead action.
5. **Accessibility:** visible focus, 44 px targets, labels, keyboard operation, reduced
   motion, 4.5:1 text contrast (3:1 for large text/UI boundaries).
6. **Performance:** no new dependency or build step without an explicit contract; keep
   the first render lean and avoid layout shift.
7. **Honesty:** provenance and "unknown/unavailable" labels survive the implementation.

## Verify

```powershell
node --check path/to/app.js
python -m pytest tests/<relevant>.py -q
```

Record exact commands and output. Do not claim a rendered viewport check unless a
browser/render tool actually ran. End with the ten-section handoff report.
