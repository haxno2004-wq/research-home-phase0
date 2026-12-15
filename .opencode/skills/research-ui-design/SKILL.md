---
name: Research UI design
description: Turn research-product requirements into an editorial, evidence-first UI with defensible type, colour, hierarchy and state decisions.
---

# Research UI design

Use for design critique, visual direction, homepage/workspace design or a UI review of a
research product. Read `docs/design/research-home/DESIGN_SYSTEM.md`,
`HOMEPAGE_DESIGN_BRIEF.md`, `HOMEPAGE_WIREFRAME.md` and `UI_AUDIT.md` first.

## Procedure

1. **Name the user and the job.** A researcher scanning literature, a collaborator
   checking a manuscript, or an author managing a submission are different surfaces.
   Do not optimise a feed for a dashboard's job.
2. **Establish the content hierarchy before decoration.** The feed/publication row is
   the page; provenance is a feature; controls are quiet. Remove anything that competes
   with the title and authors.
3. **Use the token system, not new hex values.** Warm paper, deep tide, teal evidence,
   copper attention. Check text contrast against the actual background; copper is for
   rules and large marks, `--copper-ink` for small text.
4. **One type system.** One serif stack for editorial roles (page title, section label,
   publication title, rail heading) and one sans stack for interface controls. Do not
   let a later cascade block silently replace an earlier intent.
5. **Design states as first-class:** loading, empty, error, unavailable, saved, following,
   signed-out, permission-denied. No dead buttons, fake invitations or invented metrics.
6. **Responsive:** define behaviour at 360, 768, 1024/1040, 1200+; state what moves,
   hides, stacks or becomes a disclosure. Preserve 44 px targets and visible focus.
7. **Evidence the review.** Cite file:line for current behaviour. If you cannot render,
   say "source review only" rather than implying a screenshot review.

## Deliverable shape

- Decision summary: what changes, why, and what stays.
- Component/state table: role, content, action, empty/error behaviour.
- Responsive table with explicit breakpoints.
- Accessibility notes: contrast pairs, focus order, keyboard, reduced motion.
- Handoff report with the ten required sections and limitations.

Do not edit the v2 prototype unless the task explicitly assigns implementation in an
isolated worktree and after the design direction is approved.
