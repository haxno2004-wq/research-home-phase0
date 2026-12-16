# Shell v3 — Handoff

**Author:** OpenCode (manual; `ui-ux-designer` subagent failed on provider usage limit)  
**Date:** 2026-12-16  
**Status:** owner decision pending

## What was done
- Audited the current shell: `research_hub/static/style.css` (token layers, late overrides), `index.html` (masthead, rail, developer link), `app.js` (startup IDs, feed rows, states), plus the existing UI audit (`docs/design/research-home/UI_AUDIT.md`) and design system (`docs/design/research-home/DESIGN_SYSTEM.md`).
- Inspected the rendered preview screenshots: home, sign-in, owner admin (`C:\Users\HAXNO\AppData\Local\Temp\opencode-browser-*`).
- Drafted three shell directions in `docs/design/shell-v3/DIRECTIONS.md`: Reading Room (editorial), Workbench (tool-first), Studio (manuscript-first), each with IA, masthead, rail, content surface, typography, colour tokens, spacing/radius, motion, states, responsive breakpoints, accessibility, regression risks. Includes an owner decision sheet and phased implementation plan.

## Files created
- `docs/design/shell-v3/DIRECTIONS.md`
- `docs/design/shell-v3/HANDOFF.md`

## Limitations
- No live site screenshots or browse citations were collected (the `ui-ux-designer` subagent hit its provider usage limit before completing research). Reference lineage is stated as general design knowledge, not claimed browse data. If you want live-site screenshots, this needs re-running in an environment with provider access.
- No application files were edited. The current shell remains unchanged.

## Recommended next action
Owner selects direction A / B / C from the decision sheet in DIRECTIONS.md. Then:
1. Create an implementation worktree/branch (e.g. `shell-v3-reading-room`).
2. Phase 1: shell-only — one token block in `style.css`, masthead, left rail, page header, responsive breakpoints, state grammar. Delete superseded CSS layers in one commit; do not append another override block.
3. Verify in the local preview at 360 / 768 / 1024 / 1280 with keyboard, focus, contrast and reduced-motion checks.
4. Phase 2+: apply row grammar per page (feed, portfolio, papers, documents).

## Suggested commit style
`Phase 0: shell v3 — <direction> design direction (v0.14.3)`
