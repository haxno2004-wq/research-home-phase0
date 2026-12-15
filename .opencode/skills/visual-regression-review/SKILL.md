---
name: Visual regression review
description: Capture, compare and document visual evidence for UI changes without inventing screenshots or treating source inspection as rendering.
---

# Visual regression review

Use when a UI change needs visual evidence and a browser/screenshot capability exists.
This procedure does not install a browser stack; discover the available tool first.

## Procedure

1. **Establish the baseline.** Use the approved prototype/commit and name the viewport,
   theme, OS/browser and font environment. A screenshot without its environment is weak
   evidence.
2. **Run the app locally.** Use loopback only. Never point a test at production data or
   private manuscripts. Prefer a demo/test account and isolated database.
3. **Capture states:** default, loading, empty, error, saved, signed-out, permission-denied
   and the key responsive widths (360, 768, 1040, 1200+). Keyboard focus is a state too.
4. **Compare** intended changes against the design contract. Record:
   - viewport and artefact path;
   - expected vs observed;
   - layout shift, overflow, clipped text, contrast or focus regression;
   - console/network errors.
5. **Classify** as pass, regression, or not-run. A source-code review is not a visual pass.
6. **Hand off** to the builder with reproducible steps; do not edit builder files.

## Honesty rules

- Never fabricate a screenshot path, a pixel diff or a viewport result.
- If the app cannot start because the database or environment is absent, record the
  blocker and stop. Source review can continue as a separate, labelled activity.
- Store evidence under `.handoff/agents/<agent>/<task-id>/` or the task's evidence path.
- The final report must state which states/viewports were actually rendered.
