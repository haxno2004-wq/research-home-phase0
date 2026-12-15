---
name: Responsive accessibility
description: Verify a web interface at defined viewports with keyboard, focus, contrast, semantics and reduced-motion checks, and report exact evidence.
---

# Responsive accessibility

Use for UI verification, not as a substitute for implementation. The verifier must not
edit builder files.

## Test matrix

| Width | What to prove |
|---|---|
| 360 | no horizontal scroll; masthead actions reachable; readable line length |
| 768 | content order remains sensible; rail does not disappear without an alternative |
| 1024/1040 | breakpoint transition; no clipped controls; 44 px targets |
| 1200+ | claimed desktop rail width and feed hierarchy actually render |

At each width check: horizontal overflow, text clipping, focus visibility, tab order,
control names, zoom at 200%, and reduced motion.

## Keyboard and semantics

- Tab through every interactive element; focus must be visible and never trapped.
- Escape closes overlays; focus returns to the opener.
- Icon-only controls have accessible names; form fields have labels, not placeholders.
- Landmarks and heading order match the page structure; one `h1`.
- Status messages are announced where appropriate; errors are adjacent to the field.

## Contrast

Use the actual token/background pair. Text below 4.5:1 fails; large text and essential
UI boundaries need at least 3:1. Do not use copper `#A65C3B` for small body text.

## Browser evidence

If a browser/screenshot tool is available:

1. Capture each viewport and save the artefact path.
2. Record console errors and failed network requests.
3. Test keyboard navigation, not only DOM inspection.
4. Compare against the approved design, not against personal taste.

If no browser tool is available, say **not run** and provide a source-only review. Do not
call a source inspection a visual test. Record exact commands, screenshots, failures and
limitations in the ten-section handoff report.
