# T-101 — Independent Design Critique: “The Reading Room”

**Task:** T-101 · **Agent:** ui-ux-designer · **Date:** 2026-12-09
**Direction under review:** The Reading Room (warm paper, tide spine, teal action, copper attention)
**Status of that direction:** proposal awaiting owner approval, not a settled licence
**Review type:** source and document review only. No application page was loaded, rendered or screenshotted. No browser was connected. No test suite or app start was performed.

## Evidence basis and legend

Read in full: `AGENTS.md`, `docs/design/research-home/UI_AUDIT.md`, `DESIGN_SYSTEM.md`, `HOMEPAGE_DESIGN_BRIEF.md`, `HOMEPAGE_WIREFRAME.md`, `FREEBUFF_REVIEW.md`, `research_hub/static/index.html` (147 lines), `style.css` (1,851 lines), `app.js` (4,077 lines), and `scripts/agent_handoff.py` to learn the report contract.

Tags used below:

- **[LIVE]** confirmed by reading the current prototype source; line references are supplied.
- **[PROPOSED]** stated in the Phase 0 design documents; line references are supplied.
- **[OPEN]** a decision the documents leave unresolved; not silently answered here.
- **[AUDIT]** an existing audit finding I verified or qualified, not an independent render.

The audit’s own limits apply and are preserved: the worktree has no `.venv` or live database, so the app was not started (`UI_AUDIT.md:15`). I did not independently inspect `homefeed.py`, the API layer or the database; backend claims in this critique are attributed to the audit and are not presented as my verification.

## Verdict

**The direction is defensible; the implementation contract is not yet ready.**

The Reading Room correctly diagnoses the live problem: an editorial feed exists in the stylesheet but loses the cascade, and the rendered homepage is a card grid. The de-boxed layer at `style.css:1032-1071` is overridden by the Evidence Desk block at `style.css:1548-1569`; the page title is sans at `style.css:1459`, while feed titles are serif at `style.css:1556-1557`; the rail is four carded modules (`app.js:782-825`, `style.css:1567-1569`). The proposal’s destination — hairline rows, serif publication titles, one quiet context rail, no KPI strip, honest provenance — is the right one.

The proposal is not yet implementation-ready for six reasons, in descending severity:

1. It is written as a **global** design-system migration while the brief forbids restyling unrelated surfaces, and the existing token names are used across the whole app. As written, deleting the old palette would blank shared cards, tables, modals and auth surfaces.
2. The responsive arithmetic **does not deliver the claimed 640–780 px feed** at 1180–1280 px.
3. The dark theme **omits the semantic tokens** that the component specs use.
4. The page identity **“For You”** conflicts with the audit’s recommendation and with the honest presentation of the `broad` feed mode.
5. The toolbar’s **“Following” filter is not backed by the loaded set**; it is a data-source switch presented as an attribute filter.
6. The row spec **loses the per-author Follow action**, and its “Following” marker can misattribute a followed author who is not among the first three names.

These are contract problems, not taste problems. They should be settled in the documents before Phase 1 UI code.

## What is defensible (keep)

- **[LIVE] The de-boxed intent is real and is the right ancestor.** `style.css:1032-1071` removes panel, border, radius and shadow from feed rows; `style.css:1549-1554` re-boxes them. The proposal chooses the earlier layer and deletes the later one (`DESIGN_SYSTEM.md:7,446-451`). That is a restoration, not an alien import.
- **[LIVE] The warm palette is already in the file.** Atlas defines parchment `#F3EBDD`, navy `#173A5E` and copper `#B5653A` at `style.css:6-23`; the live Evidence Desk overrides it with cool `#F1F5F6` at `style.css:1247-1295`. The Reading Room’s `#F5EFE3 / #14353C / #155E63 / #A65C3B` is a refinement of an existing direction, not a new brand.
- **[PROPOSED] The measured palette is disciplined.** I spot-checked three claimed pairs by hand: ink `#1C2A2E` on paper `#F5EFE3` ≈ 12.91, muted `#566565` on paper ≈ 5.32, copper `#A65C3B` on paper ≈ 4.35. They reproduce the table at `DESIGN_SYSTEM.md:31-58`. The “copper for rules/large, copper-ink for text” rule (`:62`) is the correct way to keep AA.
- **[LIVE] Honesty is the strongest existing product quality.** The feed states its source, cache age, cooldown and errors (`app.js:675-708`); retracted/non-article records are filtered server-side (per audit `:69`); private follows are local (`app.js:930-946`). The proposal keeps this tone instead of replacing it with marketing.
- **[PROPOSED] The rail is reduced to value.** Removing the KPI strip (`app.js:782-790`) and the four equal cards (`:792-825`) in favour of terms, researchers, deadlines and provenance is the right response to the audit’s P1-1 (`UI_AUDIT.md:96`).
- **[PROPOSED] Accessibility is treated as a standard, not a checklist.** The focus ring, landmarks, reduced-motion rule and target-size table (`DESIGN_SYSTEM.md:394-413`) are stronger than the current app’s ad-hoc coverage. The current app already has a skip link (`index.html:13`), visible focus (`style.css:1484-1486`), `aria-current` (`app.js:4004-4021`), `aria-busy` (`app.js:4035,4053-4055`) and a modal focus trap/restore (`app.js:252-303`); the proposal should preserve these, not regress them.
- **[PROPOSED] No web fonts, no build step, no new dependency.** This matches `AGENTS.md:50-51` and the zero-cost constraint.

## Hierarchy and page identity

**H1 — [OPEN] “For You” as the page title is the wrong default and contradicts the audit.**
The brief makes “For You” the title and “RESEARCH HOME” the eyebrow (`HOMEPAGE_DESIGN_BRIEF.md:87-89`; `DESIGN_SYSTEM.md:249-257`). The audit recommends the inverse: page title “Research Home”, eyebrow “For You” (`UI_AUDIT.md:88`). The live page is “Your research workspace” (`app.js:1008`), with a sr-only `<h1>` “Research Home” (`index.html:132`) and tabs “Recent works” / “Following” (`app.js:1015-1017`).

The feed has three modes: `personalized`, `broad-fallback`, `broad` (`app.js:676-688`). In `broad` mode there is no research signal; the feed is “recent articles across all fields”. Calling the largest word on the page “For You” in that state is a promise the data does not support. The audit’s hierarchy (“Research Home” as identity, “For You” as the feed label) solves this without losing the personalised idea. **Recommendation:** adopt the audit hierarchy, and let the feed label change to “Recent research” in `broad` mode. This is an owner decision because “For You” is the brief’s chosen identity.

**H2 — [LIVE] The proposed visible `h1` would duplicate the shell `h1`.**
`index.html:132` contains `<h1 id="pageTitle" class="sr-only">Research Home</h1>`; `app.js:4032` updates it on every route. The proposal makes the visible “For You” an `h1` (`DESIGN_SYSTEM.md:249-257`). If both remain, the page has two `h1`s, violating the proposal’s own rule (`:413`). **Recommendation:** the visible page title becomes the only `h1`; `#pageTitle` is demoted to a non-heading route label or removed, and `document.title` is updated separately. This must be written into the implementation notes.

**H3 — [LIVE] The proposed eyebrow repeats the sr-only route label and the nav item.**
The eyebrow “RESEARCH HOME” would sit above “For You”, while the nav item is “Research home” (`index.html:118`) and the accessible route name is also “Research Home” (`app.js:4032`). Three occurrences in the first screen is semantic noise. If the audit hierarchy is adopted, the eyebrow becomes “FOR YOU” and the duplication disappears. If the brief hierarchy is kept, mark the eyebrow `aria-hidden="true"` or change it to a mode label (“PERSONALISED”, “BROAD RECENT”).

**H4 — [LIVE] The current page head carries a workspace sentence, not a feed identity.**
The live deck says “Discover recent literature, keep manuscripts moving, and trace each record to its source” (`app.js:1009`). That is a workspace description, not a reading-surface invitation. The proposal’s deck (“Recent work matched to your research terms and the researchers you follow”, `HOMEPAGE_DESIGN_BRIEF.md:89`) is better for `personalized` mode but **false in `broad-fallback` and `broad` mode**. The deck must be mode-specific, using the same three-way distinction as `homeLatestMeta` (`app.js:676-688`). A static deck is a silent honesty regression.

**H5 — [PROPOSED] The page head spends too much vertical budget before the first row, and the budget is unstated.**
At 1440 the proposed head contains eyebrow + 44 px title + deck + rule + interest line, then the toolbar, then rows (`DESIGN_SYSTEM.md:249-264`; `HOMEPAGE_WIREFRAME.md:98-114`). The current head contains a 29 px h2 + deck + actions + tabs + two status paragraphs (`app.js:1006-1023`). The proposal removes one status paragraph but adds the eyebrow and interest line. “The feed is the page” is a weight claim, not a first-row-position claim, but the design should set a budget (for example, first row title visible within 300 px of the utility bar at 768 and 360) and test it. This is a P2 craft item, not a blocker.

## Typography

**T1 — [OPEN] Two serif families contradict the “one serif family for editorial roles” rule.**
The design system defines `--font-display` (“Iowan Old Style”, “Palatino Linotype”, Georgia) and `--font-reading` (Georgia) at `DESIGN_SYSTEM.md:108-114`, then uses display for page/feed/rail headings and reading for abstracts/citations (`:117`). That is two serif voices, not one. On this Windows machine, display resolves to Palatino Linotype and reading to Georgia; a feed row would mix a Palatino title with a Georgia abstract when the disclosure opens. On macOS, display resolves to Iowan; on a bare Linux client it falls through to Georgia or generic serif. The result is three different display voices across platforms.

The system’s own approval point asks whether to accept “the single serif display + Georgia reading pairing” (`DESIGN_SYSTEM.md:461`), so this is acknowledged, not hidden. **Recommendation:** for Phase 1, put Georgia first in **both** stacks and create hierarchy with size, weight and tracking. That honours the one-serif rule, reduces platform drift, and still reads as editorial. If the owner wants a true display face, approve it explicitly as a two-family exception and test Palatino/Iowan rendering at 1440 and 360.

**T2 — [PROPOSED] The type scale and the component specs disagree.**
- `--text-h2` is 26 px “Rail module heading, modal heading” (`DESIGN_SYSTEM.md:125`), but the rail module heading is specified at 17–18 px (`:324`).
- `--text-h3-sm` is 19 px (`:127`), but the wireframe’s responsive table says 21 px at 768 (`HOMEPAGE_WIREFRAME.md:371`).
- Status tokens use 10–10.5 px (`DESIGN_SYSTEM.md:304-306`), but `--text-micro` is 11 px (`:133`).
- Row provenance is 11.5 px (`:284`), a size that is not in the scale.
- The brief says the abstract is 15 px (`HOMEPAGE_DESIGN_BRIEF.md:117`); the design system says 16 px Georgia (`DESIGN_SYSTEM.md:282`).

These are small numbers with large consequences: they are exactly the “hardcoded at component level” drift the audit flags (`UI_AUDIT.md:113`). **Recommendation:** either add explicit tokens (`--text-rail`, `--text-provenance`, `--text-status`) or snap to the existing scale; do not leave both.

**T3 — [PROPOSED] “Max 3 lines” has no mechanism and conflicts with the 38ch title cap.**
The row spec says feed title 22 px, 1.25 line-height, max 3 lines (`DESIGN_SYSTEM.md:279`); the typographic rules say titles may run to 38ch (`:139`). At 22 px, 38ch is roughly 420 px, while the feed column is intended to be 640–780 px. A 38ch cap makes two lines, not three; a 3-line cap in a 700 px column allows roughly 90–105 characters. More importantly, no clamp/ellipsis/full-title fallback is specified. Academic titles often exceed three lines at 360 px. **Recommendation:** define `-webkit-line-clamp` (or a max-height) plus an accessible full-title fallback (the link’s `title` is not enough), or allow four lines on mobile and drop the 3-line claim. This is an implementation-ready decision, not a preference.

**T4 — [LIVE] The current font drift is worse than the proposal admits, and the proposal only partly fixes it.**
The live final cascade uses sans for page headings (`style.css:1459`), Cambria via `--font-reading` for feed titles (`:1556-1557`), Constantia in the earlier dead layer (`:1053`), and Constantia/Cambria for base headings (`:881`). The proposal removes the Constantia/Cambria mix but introduces a Palatino/Georgia mix (T1). It also leaves the rest of the app on `var(--font-ui)` (`style.css:1344`) and `var(--font-reading)` (`:1294`), so a homepage-only type change would make Home feel like a different product from Papers, Documents and Settings. This is the typography half of the scope problem in M1.

**T5 — [PROPOSED] The measure rules are stated in `ch` but the column is controlled in px.**
`--feed-measure: 74ch` (`DESIGN_SYSTEM.md:168`) and “72ch abstracts, 74ch descriptions” (`:139`) are body-text measures, while the feed column is 640–780 px (`:172`). The relationship is not defined: is the column capped at 74ch, or is the text inside capped? At 15 px UI, 74ch is roughly 550 px; at 16 px Georgia, 72ch is roughly 570 px. If the column is 700 px, the abstract will be narrower than the row, leaving a ragged right edge by design. That can be good, but it must be intentional. **Recommendation:** state the measured max-width per text role in px at the reference viewport, or confirm that the abstract is deliberately narrower than the title/action row.

**T6 — [PROPOSED] The serif title weight is 600, but the live serif is 650 and the system sans uses 650–670.**
`DESIGN_SYSTEM.md:140` says feed title serif weight 600; buttons and page heads use 600–670 (`:300`, `:1460` live). Weight 600 on Palatino/Georgia may render heavier or lighter than on the fallback. This is minor, but it is the kind of cross-platform drift that the type system is supposed to remove. Pick one weight per role and test it on Windows and macOS.

## Colour and contrast

**C1 — [PROPOSED] The dark theme omits every semantic token the components use.**
The light table defines `--ok`, `--ok-soft`, `--bad`, `--bad-soft`, `--warn`, `--warn-soft`, `--info`, `--info-soft` (`DESIGN_SYSTEM.md:49-56`). The dark table (`:69-88`) defines none of them. Yet the component specs use `--ok` for `OPEN ACCESS` (`:281,304`), `--bad` for the error notice and `RETRACTED` (`:307,347-349`), `--warn` for stale/required states (`:354`), and `--info` for informational notices. If dark mode is implemented from this document, those tokens fall back to the **light** values, producing light semantic patches on a dark page — or worse, if only the soft surfaces are overridden, unreadable pairs. The current live CSS does define dark variants for all of them (`style.css:1313-1321`), so this is a regression against the existing implementation, not a pre-existing gap.

**Recommendation:** add the full dark semantic set with tested text-on-soft pairs before approving dark mode, or defer dark mode and remove both theme controls (`index.html:72-75`; settings handlers `app.js:3683-3684`). This is an owner decision (D6).

**C2 — [PROPOSED] The most important control pair is not in the tested table.**
The primary button is white text on `--teal` (`DESIGN_SYSTEM.md:294`), but the table tests `--teal` on paper, not white on teal. I calculate white on `#155E63` at ≈7.47:1, which passes comfortably, but the document’s discipline is “the pairs above are the tested combinations” (`:64`). Add “white on teal 7.47” (and white on teal-ink/tide for hover/active) to the table, or the rule is not actually enforced.

**C3 — [PROPOSED] `OPEN ACCESS` uses `--ok` on paper, a pair the rules say not to use.**
The component spec says the token is `--ok` text next to the venue (`DESIGN_SYSTEM.md:281`), while the colour rules say “Do not put `--ok` text on `--paper` if a softer alternative exists; the pairs above are the tested combinations” (`:64`). I calculate `--ok #376A4F` on paper `#F5EFE3` at ≈5.49:1 — it passes AA, but it is not the tested pair (`ok` on `ok-soft` is 5.32). **Recommendation:** either add `ok` on paper as a tested pair (it passes), or keep the token on `ok-soft` and accept that it becomes a quiet chip/surface, not a bare text token. Do not leave the rule and the component contradicting each other.

**C4 — [PROPOSED] The disabled “Soon” style fails the system’s own contrast standard.**
`DESIGN_SYSTEM.md:231` specifies disabled “Soon” items at `--rail-muted` with **60% opacity**. `--rail-muted #A9BDBB` on `--tide #14353C` is ≈6.66:1 at full opacity; compositing 60% over the tide gives approximately `#6D8788`, which I calculate at ≈3.41:1. That is below 4.5:1 for the 13.5 px label and the 10 px “Soon” token. Inactive controls are exempt from WCAG 1.4.3 in the strict sense, but the design intent is to communicate future surfaces; unreadable text defeats it. **Recommendation:** keep the text at full `--rail-muted` contrast and signal disabled status with `aria-disabled`, no hover, `cursor: default`, and a visible “Soon” label. If opacity is kept, raise it to a measured ≥4.5:1 (roughly 80%+) and state the measured pair.

**C5 — [PROPOSED] The “Soon” ARIA pattern contradicts itself.**
The design system says `aria-disabled="true"` and `cursor:not-allowed` (`DESIGN_SYSTEM.md:231`); the wireframe says “not focusable as links; if they must be discoverable, use a disabled button with `aria-disabled` and a description” (`HOMEPAGE_WIREFRAME.md:221`). `aria-disabled` is for focusable elements; a non-focusable `<span>` cannot use it meaningfully, and a disabled `<button>` is skipped by keyboard users. **Recommendation:** choose one: (a) a non-interactive list row with a visible “Soon” tag and no `aria-disabled`; or (b) a focusable `<button aria-disabled="true">` with an accessible reason, which keeps it discoverable. The current audit’s honesty rule (“every visible action works or is explicitly unavailable”, `HOMEPAGE_DESIGN_BRIEF.md:220`) favours (b) if the group is kept at all.

**C6 — [LIVE] “No glass” is not yet true of the existing modal.**
The live `.modal` uses `backdrop-filter: blur(3px)` on a translucent scrim (`style.css:1691`), which is precisely the glass effect the direction forbids (`DESIGN_SYSTEM.md:65`). The proposal does not mention removing it. **Recommendation:** delete `backdrop-filter` and use a flat scrim (for example, `rgba(14,41,47,.52)`) for the cite modal and all overlays. Similarly delete the dead `--appWash` / `--graphWash` gradients (`style.css:20-21,855,875`) so a future rule cannot reintroduce them.

**C7 — [PROPOSED] “No coloured shadows” contradicts the overlay tokens.**
The rule says “no gradients, no glass, no glow, no coloured shadows” (`DESIGN_SYSTEM.md:65`), but `--shadow-popover` and `--shadow-overlay` are tinted with tide `rgba(20,53,60,…)` (`:204-205`). The intent is presumably “no chromatic glow”; the wording bans the tokens themselves. **Recommendation:** say “no chromatic glow; neutral or ink-tinted shadows only on overlays”, or switch the overlay shadows to neutral black at low alpha. This is a wording fix, but it prevents a pointless review argument later.

**C8 — [PROPOSED] The hairline row separator is decorative at 1.38:1, which is a perceptual risk.**
`--rule #D8CCB8` on `--paper #F5EFE3` is 1.38:1 (`DESIGN_SYSTEM.md:39`). WCAG does not require decorative separators to meet 3:1, and the system explicitly calls it decorative (`:63`). But the entire de-boxed feed depends on this hairline to separate rows; on a dim or low-quality display it will nearly vanish, leaving rows to be separated only by whitespace. **Recommendation:** either accept that rows are whitespace-separated and use the rule as an optional refinement, or use a slightly stronger rule (`--rule-strong` at 3.49:1 would be too heavy; consider an intermediate token at ~2:1) for row boundaries. Do not claim the hairline is structural while treating it as decorative.

## Responsive layout and breakpoints

**R1 — [PROPOSED] The claimed feed measure is arithmetically false at 1180–1280 px.**
`DESIGN_SYSTEM.md:171-172` says desktop is `rail 248px | main` with `feed minmax(0,1fr) + 36px gap + context 300px`, and “The feed column should land between 640 and 780 px at 1280–1440 px.” Using the document’s own `--gutter: clamp(20px, 3vw, 40px)` (`:167`):

| Viewport | Rail | Gutters (2×) | Context | Gap | Resulting feed |
|---|---|---|---|---|---|
| 1440 | 248 | 80.0 | 300 | 36 | **776** |
| 1280 | 248 | 76.8 | 300 | 36 | **619** |
| 1180 | 248 | 70.8 | 288 | 36 | **537** |

At 1280 the feed is 619 px, not 640+; at 1180 it is 537 px, which is narrower than the current live feed at the same width (roughly 541 px, from `style.css:1452,1548,1720`). The full three-region layout only reaches the stated minimum at about 1360 px. The wireframe tests 1440 and 1024 but not the 1180–1279 band (`HOMEPAGE_WIREFRAME.md:362-374`), so the worst case is untested.

**Recommendation (pick one before mockups):**
- raise the compact breakpoint to 1280 so the context collapses before the feed gets too narrow; or
- reduce context to 260 px and rail to 232 px at 1180–1279; or
- lower the stated minimum to 540 px and accept heavier title wrapping.

Also reconcile `--content-max: 1240px` (`:166`) with “max width 1160–1200 inside the gutters” (`:171`). At 1600 px the 1240 cap and the 780 feed claim cannot both hold.

**R2 — [PROPOSED] The breakpoint taxonomy calls 768 px “Mobile”, but the wireframe gives it a tablet layout.**
The tokens define “Tablet 900–1023” and “Mobile 640–899” (`DESIGN_SYSTEM.md:183-184`). The wireframe’s 768 px view is a tablet layout with a nav drawer and a collapsed context disclosure (`HOMEPAGE_WIREFRAME.md:156-188`), while the design system says mobile context becomes a sheet (`:174,184`). A 768 px iPad portrait is not a phone, and it is one of the four required test viewports (`HOMEPAGE_DESIGN_BRIEF.md:223`). **Recommendation:** rename the 640–899 band “Tablet portrait / large phone” and split the context rule: 768 uses the disclosure; <640 uses the sheet. Do not let one band name hide two different layouts.

**R3 — [PROPOSED] The 1024 px context strip has no module-selection or empty rule.**
The strip is described as “Terms · Researchers” with a “More context” disclosure (`HOMEPAGE_WIREFRAME.md:54-81`), but the rail is allowed five modules (`DESIGN_SYSTEM.md:329`) and modules may be empty (`HOMEPAGE_DESIGN_BRIEF.md:143`). If terms are empty in `broad` mode and there are no suggestions, the strip has no content. **Recommendation:** specify a priority order and a minimum: show at most two modules with data; if none has data, collapse the strip entirely and keep “About this feed” as a single line below the toolbar or in the footer. This is also the 1024-half of B4.

**R4 — [PROPOSED] Settings and theme lose a home at small widths.**
The design system puts Settings, theme and account in the rail foot (`DESIGN_SYSTEM.md:232`), but the current rail foot is hidden at ≤900 (`style.css:1740`) and the current Settings icon is hidden at ≤480 (`:1805`), with Settings still reachable through the profile menu (`index.html:102`). The brief says at <900 keep menu, wordmark, search, add and profile; move theme/settings into the profile menu (`UI_AUDIT.md:103`). The wireframe’s 360 mock shows menu, “Research”, search and add — no profile (`HOMEPAGE_WIREFRAME.md:229`), which contradicts the brief. **Recommendation:** keep the profile menu at 360 and make it the owner of theme/settings; do not rely on a rail foot that is hidden. Write this into the 6.2 utility-bar spec.

**R5 — [PROPOSED] The wordmark’s small-width treatment is undefined.**
The rail wordmark is 20 px display serif (`DESIGN_SYSTEM.md:226`); at <900 the rail is a drawer, so the utility bar must carry identity. The wireframe uses “Research Platform” at 768 and “Research” at 360 (`HOMEPAGE_WIREFRAME.md:160,229`), but the design system does not say when or how the wordmark shortens. The current brand is “HAXNO Research Hub” at 15.5/13 px (`style.css:924,1804`). **Recommendation:** define a short form (a mark plus a 2–3 word name) and its breakpoint, and test it at 360 with the menu, search, add and profile controls present.

## Component states and actions

**S1 — [LIVE] Saved state is not persistent or specified.**
The live row always renders “Save to library” (`app.js:669`); only the clicked button’s label changes to “Saved ✓” / “In library” (`app.js:909-910`). Any re-render (for example, following an author, switching tabs, refreshing) resets it to “Save to library” because the row template has no membership field. The proposal says `Save` toggles Saved with optimistic UI and rollback (`HOMEPAGE_DESIGN_BRIEF.md:127`; `DESIGN_SYSTEM.md:283`) but never specifies the Saved visual, the rollback copy, or how membership survives reload. This is an audit P1-10 (`UI_AUDIT.md:105`) that the design system has not closed. **Recommendation:** add a `saved` state to the row contract, render a quiet “Saved” with a check (not a filled primary button), and back it with a membership query or a field in `/api/feed`. Rollback copy: “Could not save — not added to your library.” Do not claim persistence until the API supports it.

**S2 — [PROPOSED] The state machine is a list, not a matrix.**
The design system defines loading, empty, error, stale and refreshing individually (`DESIGN_SYSTEM.md:331-359`), but not their combinations: error + cached rows, error + no rows, stale + refreshing, cooldown + error, empty + provider error, broad mode + no items. The live code combines some of these (`homeErrorsHTML` uses `r.stale`, `app.js:700-708`; `homeFreshness` shows cached/cooldown, `:691-698`), and the result is three overlapping cache indicators. **Recommendation:** add a precedence table:
1. no data + error → error state, no rows;
2. cached rows + error → one error notice + rows + one “CACHED · retrieved …” label;
3. stale but no error → one quiet stale line + Retry;
4. refreshing → button state only, rows unchanged, no layout shift;
5. cooldown → visible helper text, not a silent disable.
This prevents two engineers implementing different banners.

**S3 — [PROPOSED] The row spec has no missing-metadata variants.**
The live renderer handles absent fields: venue fallback (`app.js:650`), title fallback (`:655`), authors fallback (`:640`), no DOI (`:667`), no abstract (`:658`), retrieval time unavailable (`:601`). The proposed row assumes a title, three authors, venue, date, DOI and abstract (`DESIGN_SYSTEM.md:273-288`; `HOMEPAGE_WIREFRAME.md:132-143`). OpenAlex records can lack any of these. **Recommendation:** add a compact matrix: no DOI → provenance says “no DOI indexed” and `Cite` explains the missing field; no venue → omit the venue separator and show the year; no year → omit the date; no authors → “Authors unavailable”; no title → do not render a row (or render a labelled untitled record only if the API guarantees it). This is also the basis for the `Cite` disabled rule (`HOMEPAGE_DESIGN_BRIEF.md:126`).

**S4 — [OPEN] The per-author Follow action is lost, and the “Following” marker can misattribute.**
The live row exposes a Follow button per author chip, with an honest “no author ID” state when OpenAlex has no stable ID (`app.js:619-632`, `:660-663`; `style.css:687-702`). The proposed row shows a text author line, first three + “et al.”, with a `Following` suffix (`DESIGN_SYSTEM.md:280-281`), and no per-author control. The wireframe’s example puts “Following” after “et al.” (`HOMEPAGE_WIREFRAME.md:137`), which can imply that a visible author is followed when the followed author is actually the fourth or later. **Recommendation:** either (a) keep a compact “Follow authors” disclosure with 44 px hit areas and the no-ID reason, or (b) state explicitly that following moves to the rail and remove the row affordance. If the marker stays, attach it to a named visible author (prioritise followed authors in the visible three) or use “includes a researcher you follow” rather than a bare “Following”. This is both a UX and an honesty decision; do not let the marker float after “et al.”.

**S5 — [LIVE] The action set’s labels and order differ across the three documents.**
The brief orders `Open · Cite · Save · overflow Add to project` (`HOMEPAGE_DESIGN_BRIEF.md:118`); the design system makes `Save` primary and lists `Open`, `Cite`, overflow (`DESIGN_SYSTEM.md:283`); the wireframe shows `Open Cite Save ⋯ Add to project` (`HOMEPAGE_WIREFRAME.md:140`). The label `Open` is also less explicit than the review’s resolved “Open at publisher ↗” (`FREEBUFF_REVIEW.md:81`). **Recommendation:** adopt one order (`Open`, `Cite`, `Save` right-aligned as primary) and label the external action “Open at publisher” with an external-link affordance and an accessible name that includes the title. This is a small change with a large consistency payoff.

**S6 — [PROPOSED] The overflow menu is undefined.**
The design system mentions “overflow Add to project” (`DESIGN_SYSTEM.md:283`) but never defines the overflow trigger, its contents, its keyboard behaviour, or whether it exists at all widths. The wireframe shows `⋯` inline at 1440 and `[⋯ More]` at 360 (`HOMEPAGE_WIREFRAME.md:140,249`), and the brief’s mobile spec says More opens a sheet with Add to project and Copy DOI (`:259`). **Recommendation:** define a single overflow menu with: `Add to project` (disabled with an accessible reason until Phase 3), `Copy DOI` (if a DOI exists), and no other items. At desktop, the trigger may sit at the end of the action row; at mobile it is a 44 px button. If the menu cannot be implemented honestly in Phase 2, omit it and keep only the three real actions.

**S7 — [PROPOSED] “Load more” is drawn in the wireframe even though the brief says omit it.**
The brief says: “Until the API supports it, label the feed ‘20 recent works’ and omit the control. Do not fake infinite scroll” (`HOMEPAGE_DESIGN_BRIEF.md:139`). The wireframe nevertheless draws `[Load more] [Phase 3]` at 1440 and 1024 (`HOMEPAGE_WIREFRAME.md:42,114`), while its own annotation says “no control until paging” (`:128`). A visible disabled Load more is a dead control and violates the honesty rule. **Recommendation:** remove it from the Phase 2 mocks; add it only with the real offset/cursor. If a placeholder is needed for the future, put it in an annotation, not in the UI.

**S8 — [PROPOSED] The tab/filter pattern is semantically unresolved.**
The audit found the current tabs lack tab semantics and content swaps are silent (`UI_AUDIT.md:194-195`; `app.js:842-843,853`). The proposal still calls the control “tabs” (`DESIGN_SYSTEM.md:268`) but does not decide whether it is a tab widget, a set of filter buttons, or navigation. The wireframe mixes `All`, `Following` (a data source), `Open access` and `Reviews` (attribute filters) in one row (`HOMEPAGE_WIREFRAME.md:125`). **Recommendation:** do not use `role="tab"` for this. Use either:
- a view switcher (`For You` / `Following`) as links with `aria-current="page"` that switch data source; plus separate filter buttons (`Open access`, `Reviews`) with `aria-pressed`; or
- a single filter group with `aria-pressed`, but only if the API returns a following marker for each item.
Add a polite live region for the result count after a switch/filter and decide where focus goes after a tab change. This closes both the audit’s semantics finding and the data-source confusion (P0-5).

**S9 — [LIVE] The current mobile drawer already has Esc and focus return; the proposal must preserve and decide trap semantics.**
The current drawer closes on Esc and returns focus to the menu button (`app.js:304-310`); it is a disclosure dropdown without a scrim or focus trap. The wireframe demands a full-height panel with a scrim and a focus trap (`HOMEPAGE_WIREFRAME.md:185,219-221`). The design system never says whether the drawer is a modal dialog or a navigation disclosure. **Recommendation:** choose one. If it is a modal drawer, use `role="dialog"`, a scrim, a focus trap, `Esc`, and focus return (the current modal utilities at `app.js:252-303` can be reused). If it is a disclosure, keep the current pattern and drop the “focus trapped” claim. Do not ship a visual scrim with undisclosed keyboard behaviour.

**S10 — [PROPOSED] Fixed control heights conflict with the 200% zoom and 44 px requirements.**
The design system specifies a 40 px search, 36×36 icon buttons, 40 px tabs, 36 px buttons, 44 px nav rows and 32 px rail actions (`DESIGN_SYSTEM.md:243-244,268,294-298,325`). WCAG 2.2 AA’s target minimum is 24×24, but the brief’s success criterion says 44×44 “where practical” (`HOMEPAGE_DESIGN_BRIEF.md:225`) and the design system’s own table says 44×44 for primary mobile actions (`:407`). More importantly, fixed heights can clip text at 200% zoom, which the same table requires (`:399,402`). The current app uses `min-height:39px` (`style.css:1472`) and 44 px nav rows (`:1436`). **Recommendation:** use `min-height` + padding for all text controls; keep the visual size at 32–40 px where needed but provide a 44 px hit area via a pseudo-element or padding for primary touch actions (row actions, follow, menu). Test 200% zoom on the cite modal, action row and rail. This is a P1, not a polish item.

## Feed/rail balance

**B1 — [LIVE] The KPI strip and four equal cards are the live problem; removing them is correct.**
The live rail is `Your workspace` with three numbers (`app.js:782-790`), deadlines (`:792-800`), researchers (`:801-815`) and source/quota (`:816-825`), all carded at `style.css:1567-1569`. The audit’s P1-1 (`UI_AUDIT.md:96`) and the brief’s “no KPI strip” (`HOMEPAGE_DESIGN_BRIEF.md:151`) are aligned. The proposal’s removal is defensible. Keep the real links to Papers/Portfolio elsewhere; the nav already has them.

**B2 — [PROPOSED] The rail has no maximum module count or empty-rail state.**
The allowed modules are terms, collaboration (authorised only), researchers, deadlines (non-empty only) and about (`DESIGN_SYSTEM.md:329`). With hide-empty rules, a new user in `broad` mode may have only “About this feed”; a 300 px empty column would then violate “the rail exists only for user value” and waste the feed’s width. **Recommendation:** define a minimum: if fewer than two modules have data, collapse the rail column and place “About this feed” as a quiet line below the feed (or in the footer). If collaboration has no endpoint in Phase 2, state that it is not rendered at all; do not reserve a slot. Also cap the rail at its two or three highest-value populated modules (the Freebuff review argued for two; `FREEBUFF_REVIEW.md:82`), and put the rest behind a disclosure if the owner wants the longer inventory.

**B3 — [PROPOSED] The rail’s sticky behaviour may create a nested scroll trap.**
The spec says sticky from the filter row with `max-height: calc(100vh - header - 48px); overflow auto only if needed` (`DESIGN_SYSTEM.md:327`). With five modules, the rail will often exceed the viewport; a sticky, internally scrolling column beside a scrolling feed is awkward with keyboard and touch, and can hide focus targets. **Recommendation:** make only the first two modules sticky, or make the rail non-sticky below 900 px height; if it scrolls internally, give it `overscroll-behavior: contain` and a visible boundary. Test keyboard tab order through a scrolling rail.

**B4 — [PROPOSED] “About this feed” is underspecified and drops real information from the live page.**
The live page states the feed mode and window (`app.js:675-689`), cache/cooldown (`:691-698`), errors (`:700-708`), the API disclaimer (`:728,773`), the provider, coverage caveat and OpenAlex quota (`:816-825`). The proposed About module lists source, cache, cooldown, coverage and a data-sources link (`HOMEPAGE_DESIGN_BRIEF.md:149`), but not the mode, window, ranking, quota or the exact disclaimer. **Recommendation:** enumerate the About contents: mode (personalized/broad-fallback/broad), window days, ranking source, cache/cooldown, provider, coverage caveat, quota if it remains a support concern, and the API `disclaimer` rendered verbatim (not paraphrased). The page head deck can be one human sentence; About is where the caveats live. Do not silently drop the disclaimer.

**B5 — [PROPOSED] The rail’s “researchers to follow” is the only place to follow an author, but the feed row is where the intent arises.**
This is the balance consequence of S4. The rail’s suggestions are derived from the current page (`app.js:803-804`), which is a good pattern, but it forces a round trip to the rail for an author the user just read. **Recommendation:** either keep a compact row affordance (S4) or add a “Follow authors” action that opens the rail’s researcher list in context. Do not leave the only follow control in a 300 px column that may be collapsed on tablet/mobile.

## Token and migration risk

**M1 — [PROPOSED] The document asks for a global token swap while the brief forbids restyling unrelated surfaces.**
This is the largest implementation risk. The current stylesheet defines three `:root` palettes — Atlas (`style.css:6-23`), research index (`:838-858`), Evidence Desk (`:1247-1295`) — and the rest of the app uses the old names: `--bg`, `--panel`, `--surface2`, `--line`, `--lineStrong`, `--brand`, `--brandText`, `--brand-soft`, `--accent`, `--accentText`, `--accent-soft`, `--rail`, `--railInk`, `--railMuted`, `--railLine`, `--headerBg`, `--headerInk`, `--shadow`, `--shadowLg`, `--radius`, `--radiusSm`, `--radiusLg`, `--headerH`, `--font-ui`, `--font-reading`. Representative live consumers: `.card` (`style.css:1503-1504`), `.btn` (`:1472-1486`), `.toolbar` (`:1498-1501`), `table.data` (`:1536-1546`), `.modal .panel` (`:1692-1693`), `.auth-panel` (`:1677`), `.toast` (`:1696-1697`), `.graph-wrap` (`:1621-1623`), `.kcard` (`:1634-1636`). `app.js` also uses `.card` for errors, loading, empty states, follow management and settings (`app.js:570,712,714,733,756,782,792,801,816,3606,3620,3631,3645`).

`DESIGN_SYSTEM.md:446-451` says “Delete the Atlas/research-index/Evidence-Desk palettes and define the light/dark tokens once”, and `:450` says “Do not restyle unrelated modules. The new tokens will cascade; audit … and fix only regressions.” Both cannot be true if the old names are deleted: the unrelated modules do not cascade to the new names; they lose their values. **Recommendation:** choose one explicit strategy before code:
- **Phase 1A alias layer:** define the new tokens, then map every legacy name to a new token (`--bg: var(--paper); --panel: var(--sheet); --line: var(--rule); --brand: var(--teal); …`) and keep the old component rules until Phase 2. This preserves unrelated surfaces and is implementable in one small block.
- **Whole-app migration:** rewrite every reference and accept a full visual regression review of auth, papers, documents, journals, settings, admin, modals, tables and kanban. That is a larger phase and contradicts the brief’s non-goals (`HOMEPAGE_DESIGN_BRIEF.md:205`).
Do not ship a “homepage-only” redesign that silently changes every `.card` and `.btn` in the product.

**M2 — [PROPOSED] “Keep the final editorial layer” is ambiguous and could preserve the wrong block.**
`DESIGN_SYSTEM.md:449` says “Remove the duplicate `.feed-*` rules at `style.css:631-718` and keep the final editorial layer.” The “final” layer in the cascade is the Evidence Desk block at `style.css:1549-1569`, which re-boxes the feed and rail — the opposite of the intent. The de-boxed layer is at `:1032-1071`. **Recommendation:** rewrite the note to say: delete `style.css:631-718` (card layer), delete `:1549-1569` and `:1604-1612` (re-box layer), and rewrite `:1032-1071` against the new tokens. This is a one-sentence fix that prevents a catastrophic misread.

**M3 — [PROPOSED] Shared class changes would restyle the whole product even with token aliases.**
Even if the tokens are aliased, the design system’s “no shadow on cards”, `--radius-0` for page content, new page-head type and new button style reference shared classes (`DESIGN_SYSTEM.md:194-213,290-300`). The brief’s non-goal says not to redesign Portfolio, Papers, Documents, Journal Finder or Literature (`HOMEPAGE_DESIGN_BRIEF.md:205`). **Recommendation:** scope the new component rules to `.home-*` / `.feed-*` / `.rail-*` in Phase 1, or explicitly approve a whole-app visual migration. This is the same decision as M1 and should be made once, not per component.

**M4 — [PROPOSED] The verification plan is not executable in this worktree as written.**
`DESIGN_SYSTEM.md:454` asks for screenshots, axe, a contrast script, keyboard and 200% zoom. The audit states there is no `.venv` or live database here (`UI_AUDIT.md:15`), so Phase 1 needs a runnable demo fixture (the app already has `/api/demo/load`, `app.js:3686-3689`, and a demo banner, `index.html:133-136`). “Run axe” may imply a Node dependency; the repo has no Node build step (`AGENTS.md:50-51`). **Recommendation:** specify a stdlib-only/browser-native verification: start the app on 127.0.0.1:8001 with demo data, capture 1440/1024/768/360 screenshots, run `node --check research_hub/static/app.js`, use a browser accessibility panel or Lighthouse manually, and record the contrast pairs with a small script (no new dependency). Fix the brief’s “production build” criterion (`HOMEPAGE_DESIGN_BRIEF.md:227`) to “static assets serve; JS syntax check passes; pytest suite passes; no new console errors”.

## Owner decisions required before implementation

These are the decisions I will not silently make. The first six block Phase 1 code.

| ID | Decision | Why it blocks | My recommendation | Evidence |
|---|---|---|---|---|
| D1 | **Scope:** homepage-only visual change, or whole-app design-system migration? | The token/class strategy, alias layer, regression surface and phase size all depend on it. | Homepage-only for Phase 1, with a legacy alias block; schedule the whole-app migration separately. | `DESIGN_SYSTEM.md:446-451`; `HOMEPAGE_DESIGN_BRIEF.md:205`; `style.css:1503,1472` |
| D2 | **Page identity:** “For You” as the title (brief) or “Research Home” as the title with “For You” as the eyebrow/feed label (audit)? | It determines the `h1`, the eyebrow, the broad-mode honesty and the tab labels. | Adopt the audit hierarchy; keep “For You” for the personalised feed and switch to “Recent research” in `broad` mode. | `UI_AUDIT.md:88` vs `HOMEPAGE_DESIGN_BRIEF.md:87-89`; `app.js:676-688` |
| D3 | **Following semantics:** is “Following” a data-source view or a client-side filter? | The API contract, the toolbar grouping, the count and the empty state depend on it. | Make `For You` / `Following` a two-view switcher (separate data sources, as today); keep `Open access` / `Reviews` as attribute filters. Do not put both categories in one tab row. | `app.js:1029-1031,731-773`; `HOMEPAGE_WIREFRAME.md:125`; `HOMEPAGE_DESIGN_BRIEF.md:102` |
| D4 | **Author follow:** keep a per-author Follow control in the row, or move following to the rail only? | It changes the row anatomy, the followed marker, the mobile action row and a real existing capability. | Keep a compact “Follow authors” disclosure with 44 px targets and the no-ID state; do not float “Following” after “et al.”. | `app.js:619-632,660-663`; `DESIGN_SYSTEM.md:280-281`; `HOMEPAGE_WIREFRAME.md:137` |
| D5 | **Personalise/terms:** add a real interests editor, or change the links to “Add a paper / Save a source”? | “Personalise” and “Edit” currently point to a settings page with no interest controls; that is a dead promise. | Phase 2: change the links to real actions and explain that terms are derived; Phase 3: add an interests/terms editor if the owner wants explicit control. | `app.js:3600-3648` (no interests editor); `app.js:676-678`; `HOMEPAGE_DESIGN_BRIEF.md:90,96` |
| D6 | **Dark mode:** maintain with a complete semantic set, or defer and remove both theme controls? | The proposal’s dark table is incomplete; a half-theme violates the brief’s constraint. | Maintain it only after adding and testing the semantic tokens; otherwise defer and remove the masthead toggle and settings theme buttons. | `DESIGN_SYSTEM.md:69-88` vs `:49-56`; `index.html:72-75`; `app.js:3683-3684` |
| D7 | **Rail cap and empty state:** how many modules, in what order, and what happens when none have data? | A 300 px rail with one module defeats the feed-first balance; the mobile strip needs a collapse rule. | Cap at three populated modules, ordered terms → researchers → deadlines → about; if fewer than two have data, collapse the rail and put About below the feed. Do not render collaboration until an authorised endpoint exists. | `DESIGN_SYSTEM.md:329`; `HOMEPAGE_DESIGN_BRIEF.md:143-151`; `app.js:816-825` |
| D8 | **Serif pairing:** one family (Georgia) for all editorial roles, or approve Palatino/Iowan display + Georgia reading? | It affects the “one serif family” rule, platform consistency and the title/abstract voice in the same row. | Use Georgia first in both stacks for Phase 1; revisit a display face only with a rendered comparison. | `DESIGN_SYSTEM.md:108-117,461`; `style.css:881,1294,1556` |
| D9 | **Citation counts:** remove from the row, move to a “Work details” disclosure, or drop for Phase 2? | The live row shows real OpenAlex counts; the design system omits them without saying where they go. | Keep them out of the scan line; add a quiet “Cited N× in OpenAlex” in a Work details disclosure, or explicitly drop them for Phase 2. | `app.js:651-652`; `DESIGN_SYSTEM.md:273-288`; `UI_AUDIT.md:99`; `FREEBUFF_REVIEW.md:83` |
| D10 | **Wordmark:** approve the neutral name and its short form. | The mockups use “Research Platform”; the live product still says HAXNO; the 360 px bar needs a short form. | Keep a neutral placeholder for mockups, but approve a real name before Phase 1 sign-off; define the 360 px short form. | `index.html:6,8,30`; `UI_AUDIT.md:87`; `HOMEPAGE_WIREFRAME.md:160,229` |
| D11 | **Coming-next nav:** visible disabled group, or hidden until the surfaces exist? | Partial routes (Research Intelligence, Publishing) are drawn as “Soon” but map to real routes; this is either a hidden capability or a dead label. | Show only real routes in Workspace; keep a small Coming next group only for surfaces with no route, and do not label a real partial route as “Soon” without saying what is partial. | `HOMEPAGE_DESIGN_BRIEF.md:64-69` vs `HOMEPAGE_WIREFRAME.md:355-356`; `app.js:3990-4002` |
| D12 | **Phase 2 visibility:** Load more and Add to project — omit, or show disabled with a reason? | The wireframe draws both; the brief says omit Load more and allows either for Add to project. | Omit Load more entirely; omit Add to project until the project model exists, or show it in an overflow menu with an accessible “Projects arrive in Phase 3” reason. No inline dead control. | `HOMEPAGE_DESIGN_BRIEF.md:128,139`; `HOMEPAGE_WIREFRAME.md:42,114,140` |

## Smaller findings worth fixing in the documents

- **Spacing discipline:** the component specs use 14, 18, 22, 36, 44 and 52 px paddings/sizes (`DESIGN_SYSTEM.md:225,243,325`) while the scale says only `--space-*` values or optical halves (`:152-158`). Snap to the scale or add the exception explicitly.
- **Skeleton geometry:** a 22 px title bar (`:335`) is a font size, not the 27.5 px line box of a 22 px / 1.25 title; the skeleton will be shorter than the real row and cause a load shift. Size bars to line boxes and set a row min-height.
- **Provenance time:** the row example says `retrieved 9 Dec 2026` (`:284`), while the voice rules say retrieval carries time `9 Dec 2026, 14:05` (`:423`). Pick one; the live renderer uses date+time (`app.js:600-608,665`).
- **Citation modal style:** “plain-text citation” (`:365`) does not say which style. Choose one labelled author–year format for Phase 2; do not let the implementer invent APA/BibTeX.
- **Search submit:** the brief wants a visible submit action (`HOMEPAGE_DESIGN_BRIEF.md:81`); the design system only says Enter submits (`DESIGN_SYSTEM.md:373`). Keep a visible Search button/icon-button with an accessible name.
- **Result count wording:** “20 recent works” can imply the total; with no pagination, say “Showing 20 recent works” and keep the count real (`app.js:725-727`).
- **Footer/keyboard:** the feed content swap is silent (`app.js:853`); the proposal’s `aria-busy` is necessary but not sufficient. Add a polite live region for the result count and focus management for view switches.

## 1. Task ID

T-101 — Independent design critique of the Reading Room direction. Contract: `.handoff/tasks/T-101.json`. Produced by the `ui-ux-designer` agent on 2026-12-09.

## 2. Work completed

1. Read the binding task contract and the nine listed input documents in full, plus `scripts/agent_handoff.py` to learn the report contract before writing.
2. Source-reviewed the live prototype: the three `:root` palettes (`style.css:6-23,838-858,1247-1295`), the feed cascade conflict (`:1032-1071` vs `:1548-1569`), the home render path, tab behaviour, rail modules, row actions, settings surface and routes in `app.js`, the shell/nav/masthead in `index.html`, and the responsive rules (`style.css:1720,1733,1740,1805`).
3. Wrote the critique with four explicit evidence tags — **[LIVE]**, **[PROPOSED]**, **[OPEN]**, **[AUDIT]** — so that verified source behaviour, proposed design, unresolved decisions and inherited audit findings are never conflated.
4. Assessed the six required areas: hierarchy and page identity, typography, colour and contrast, responsive layout and breakpoints, component states and actions, and feed/rail balance, plus a token/migration-risk section.
5. Hand-checked the document’s claimed contrast pairs from sRGB hex values and derived the two untested pairs the critique cites (60%-opacity rail-muted, `--ok` on paper, white on teal).
6. Identified twelve owner decisions (D1–D12) with evidence and a recommendation for each; the first six are marked as blocking Phase 1 code.
7. Recorded the smaller document inconsistencies (type scale vs component specs, skeleton geometry, provenance time format, citation style, search submit, result-count wording, live-region gap).
8. Confirmed the deliverable’s structural compliance with `parse_report` by inspection; the automated checker itself could not be run (see sections 6–7).

No prototype source, design document or task file was edited. The only file written is this report.

## 3. Files inspected

- `AGENTS.md` — project constraints, stdlib-first rule, handoff loop.
- `docs/design/research-home/UI_AUDIT.md` — audited live behaviour, P0/P1 findings, verified viewports.
- `docs/design/research-home/DESIGN_SYSTEM.md` — proposed tokens, type scale, component specs, breakpoints, approval points, migration notes.
- `docs/design/research-home/HOMEPAGE_DESIGN_BRIEF.md` — product requirements, row actions, honesty rules, non-goals, success criteria.
- `docs/design/research-home/HOMEPAGE_WIREFRAME.md` — 1440/1024/768/360 layouts, row anatomy, nav inventory, annotations.
- `docs/design/research-home/FREEBUFF_REVIEW.md` — independent cross-check and resolved differences.
- `research_hub/static/index.html` (147 lines) — shell, skip link, masthead, theme toggle, sr-only `h1`, nav, demo banner.
- `research_hub/static/style.css` (1,851 lines) — token layers, cascade order, feed/rail rules, responsive and dark-theme blocks.
- `research_hub/static/app.js` (4,077 lines) — home renderers, modes, freshness/error states, tabs, rail, row actions, settings, routes, focus/modal utilities.
- `scripts/agent_handoff.py` — report parser (`:238-260`), file validator (`:263-299`), `validate_report` (`:302-313`), `check-report` command (`:716-720`).
- `.handoff/tasks/T-101.json` — binding contract, allowed and restricted files, acceptance criteria, test requirements.

Not inspected: `research_hub/homefeed.py`, the API layer, the database, any `.env*` file, `data/documents/**`, and any `data/*.db`. Backend claims in the critique are attributed to the audit; they are not presented as independently verified.

## 4. Files changed

Created `.handoff/agents/ui-ux-designer/T-101.md` (the only file changed). The prototype sources and the six design documents were read only and remain unmodified. No other file was touched.

## 5. Decisions made

**Review decisions I made (within my remit):**

- Adopted a four-tag evidence taxonomy so a source-read fact, a proposal, an unresolved question and an inherited audit finding are distinguishable in every section.
- Treated the audit’s verified cascade claim as the baseline and re-checked it in source rather than repeating it unexamined.
- Recommended the audit hierarchy (“Research Home” as identity, “For You” as the feed label) over the brief’s inverted hierarchy, because the feed has three modes and “For You” is false in two of them.
- Recommended Georgia-first in both serif stacks for Phase 1, with a two-family display face treated as an explicit owner exception rather than a default.
- Recommended a homepage-scoped alias layer for Phase 1 instead of a whole-app token rewrite.
- Classified the scope question, page identity, Following semantics, author-follow affordance, Personalise/terms promise and dark-mode completeness as blocking (D1–D6), and the remaining six as decisions that can land with the Phase 1 contract patch.

**Decisions deliberately left to the owner (not made by me):** D1 scope, D2 page identity, D3 Following semantics, D4 per-author follow, D5 Personalise/terms, D6 dark mode, D7 rail cap/empty state, D8 serif pairing, D9 citation counts, D10 wordmark, D11 Coming-next nav, D12 Phase 2 visibility. These are listed with evidence and a recommendation in the critique; none is silently resolved in the review text.

## 6. Tests executed

- **Report checker (contract test requirement 1): not executed.** The `shell` tool returned `permission.rejected: shell` in this session, so `python scripts/agent_handoff.py check-report --task-id T-101 --report .handoff/agents/ui-ux-designer/T-101.md` could not be run. I attempted it; I did not simulate or infer its result.
- **Manual structural check against the parser (substitute, not equivalent):** read `REPORT_HEADINGS` (`scripts/agent_handoff.py:68-79`), `REPORT_HEADING_RE` (`:80`), `parse_report` (`:238-260`) and `validate_report_files` (`:274-299`); confirmed the report has the ten required headings numbered 1–10 in order, one occurrence each, non-empty bodies, and that the Task ID body contains `T-101`.
- **Citation verification (contract test requirement 2):** spot-checked the load-bearing references by re-reading the target ranges in source. Confirmed: `style.css:1032-1050` (de-boxed feed), `style.css:1548-1569` (re-box layer), `app.js:675-688` (three feed modes), `DESIGN_SYSTEM.md:45-89` (light semantic pairs present, dark table lacking them), `index.html:131-137` (sr-only `h1`). The remaining references were checked against the same full-file reads during the review; no reference was found to point at a different construct. Reference density is high, so a line-level re-audit after any edit to the prototype is required.
- **Contrast calculations:** performed by hand from sRGB hex using the WCAG relative-luminance formula. Reproduced ink/paper ≈12.91, muted/paper ≈5.32, copper/paper ≈4.35; derived 60%-opacity rail-muted over tide ≈3.41 (fails 4.5), `--ok` on paper ≈5.49 (passes), white on teal ≈7.47 (passes).
- **Rendered checks (screenshots, accessibility tree, keyboard walk): not executed.** No browser was connected; the attempt returned `[browser.disconnected] No desktop browser is connected to this session`. No visual-inspection claim is made anywhere in the critique.
- **Application test suite: not run.** No code changed; the contract forbids prototype edits. The audit already records that this worktree has no `.venv` or live database (`UI_AUDIT.md:15`).

## 7. Actual test results

- **`check-report`: no result — command not run.** Status: blocked by tool permission denial, not by a failing report. I am not claiming a pass.
- **Manual structural check: pass by inspection only.** Ten headings present, ordered, unique, non-empty; `Task ID` contains `T-101`; `Files changed` names only `.handoff/agents/ui-ux-designer/T-101.md`, so the allowed-file check has a single permitted path to match. This is not the checker’s verdict; the regex and path matcher were read, not executed.
- **Citation spot-check: 5 of 5 re-read ranges matched the claim.** See section 6. Non-spot-checked references rest on full-file reads earlier in the session; they were not individually re-opened for this report.
- **Contrast arithmetic:** the three document-claimed pairs reproduced within rounding; the two derived pairs corroborate the critique’s C1/C3/C4 severity calls. Hand computation is not a calibrated measurement.
- **Feed-mode claim:** confirmed at `app.js:676-688` that `personalized`, `broad-fallback` and `broad` produce materially different copy, which is the factual basis for the “For You” honesty finding and for D2.
- **Dark-token gap:** confirmed at `DESIGN_SYSTEM.md:49-56` vs `:69-88` that the dark table contains no `--ok`, `--bad`, `--warn`, `--info` or soft pairs. The finding is reproduced, not merely quoted.
- **No browser, render, screenshot or accessibility-tree result exists for this task.** Any statement to the contrary would be false.

## 8. Limitations

1. **Source-only review.** The prototype was never started or rendered. Spacing rhythm, optical weight, hairline visibility and the actual first-row position at each viewport are reasoned from CSS, not observed. The critique says so explicitly.
2. **Backend not inspected.** `homefeed.py`, the API handlers and the database were outside the allowed inputs. Mode selection, caching, cooldown and quota claims are attributed to the audit and are not my verification.
3. **Line numbers are time-bound.** They refer to the working tree as read during this session. Another agent’s uncommitted edits (I could not run `git status`) or any later commit will shift them; references must be re-resolved before a code phase.
4. **Contrast values are hand-calculated**, not measured with a colour meter or automated tool; expect ±0.1. Only the pairs named in the critique were checked; the proposal’s full matrix, and all dark-mode pairs except those explicitly discussed, remain untested.
5. **Checker unexecuted.** The deliverable has not been machine-validated. A verifier with shell access must run the command in section 6 before this report is treated as protocol-complete.
6. **No owner dialogue occurred.** Recommendations in D1–D12 are proposals from a designer, not approvals; the owner may reject any of them.
7. **Scope of the critique.** It reviews the Phase 0 documents against the current source; it does not attempt a full WCAG 2.2 audit, a performance review, or a content/editorial review of the feed’s ranking.
8. **I do not approve this work.** Acceptance belongs to the orchestrator, the independent reviewer and the owner.

## 9. Dependencies

- **Owner decisions D1–D6 block Phase 1 code.** D2 (page identity), D3 (Following semantics) and D4 (author follow) also change the wireframe and the API contract, so they block more than styling.
- **D7–D12** can be settled in the same contract patch but do not block the first implementation slice.
- **Verifier with shell access** to run `check-report` and confirm the report validates.
- **Independent reviewer** (not the author) to check that the critique’s LIVE claims match source and that the recommendations do not overstep the brief.
- **A runnable fixture** — the app on 127.0.0.1:8001 with `/api/demo/load` data — before any rendered verification, since this worktree reportedly has no `.venv` or live DB.
- **Freebuff’s review** (`FREEBUFF_REVIEW.md`) is already an input and is treated as corroboration, not as my evidence.

## 10. Recommended next action

1. **Owner:** answer D1 and D2 first (scope strategy and page identity). They determine the token plan, the `h1`, the eyebrow, the mode-specific deck and the tab labels; every other fix depends on them.
2. **Owner + designer:** settle D3–D6 in the same pass, because they touch the API contract, the row anatomy, a real missing settings surface and the theme toggle.
3. **Orchestrator:** open a small documentation-contract task to correct the arithmetic error (R1), add the dark semantic set (C1), make the feed copy mode-specific (H4), and resolve the dead Personalise/Edit, Following-filter and Load-more promises (D5, S7, S8). No UI code until that patch lands.
4. **Verifier:** run `python scripts/agent_handoff.py check-report --task-id T-101 --report .handoff/agents/ui-ux-designer/T-101.md` in a shell-enabled session and record the actual exit status and output. If it fails, return the exact error rather than editing the heading structure blindly.
5. **Phase 1A, only after 1–4:** implement the alias layer and the `home-*`-scoped editorial rules, then perform the rendered verification the critique specifies at 1440/1024/768/360 with keyboard, 200% zoom, reduced motion and the manual contrast list.

I am not approving this deliverable; acceptance is the orchestrator’s, the reviewer’s and the owner’s call.
