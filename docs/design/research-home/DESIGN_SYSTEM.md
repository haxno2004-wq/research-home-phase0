# Design System — The Reading Room

**Phase:** 0 proposal
**Applies to:** Research Home / For You, and the components it shares with the wider product
**Status:** awaiting owner approval before Phase 1 high-fidelity work

The Reading Room is an editorial research index: warm paper, a deep tide spine, teal for evidence and action, muted copper for attention. It restores the current app’s best existing intent — de-boxed publication rows with serif titles — which the live cascade currently overrides at `style.css:1548-1554`, and replaces the stacked dashboard layers with one coherent token system.

All colours below were contrast-checked. Ratios are WCAG 2.x relative-luminance ratios for the stated pair.

---

## 1. Design principles encoded

| Principle | Token/component consequence |
|---|---|
| The feed is the page | One wide central column; 300 px context rail; no KPI tiles |
| Editorial hierarchy | Serif display + feed titles; sans interface; small-caps labels; hairline rules |
| Provenance is a feature | A dedicated provenance line in every row; source/caveat module in the rail |
| One accent | Copper for active rules, attention and provenance; teal for links and primary actions |
| Restrained surfaces | Radius 0 for page content; 3 px for controls; 6 px for overlays; shadows only on overlays |
| Honest states | State components use the same type/rule language; no fake data, no dead buttons |
| Private by architecture | No visual pattern encourages client-side filtering of private data |

---

## 2. Colour tokens

### 2.1 Light theme (default)

| Token | Hex | Role | Checked pair | Ratio |
|---|---|---|---|---|
| `--paper` | `#F5EFE3` | Page ground | — | — |
| `--sheet` | `#FCF8EF` | Rare bounded surface: modal, search, popover | ink on sheet | 13.95 |
| `--wash` | `#EDE4D4` | Hover, selected row, table head | muted on wash | 4.83 |
| `--ink` | `#1C2A2E` | Primary text | ink on paper | 12.91 |
| `--ink-2` | `#45565A` | Secondary text, authors | ink-2 on paper | 6.71 |
| `--muted` | `#566565` | Metadata, labels, provenance | muted on paper | 5.32 |
| `--rule` | `#D8CCB8` | Decorative hairline | — | 1.38 (non-text) |
| `--rule-strong` | `#8D7D65` | Input borders, essential boundaries | on paper | 3.49 |
| `--tide` | `#14353C` | Navigation spine, cover | rail ink on tide | 11.64 |
| `--tide-deep` | `#0E292F` | Rail foot, pressed state | rail ink on tide-deep | 13.6 |
| `--teal` | `#155E63` | Links, primary action | teal on paper | 6.52 |
| `--teal-ink` | `#0E4A4E` | Link hover/pressed, teal text on soft | on teal-soft | 8.37 |
| `--teal-soft` | `#E2EEEA` | Selected filter, quiet evidence surface | teal on soft | 6.27 |
| `--copper` | `#A65C3B` | Active rule, dot, large accent | on paper | 4.35 (large/rule only) |
| `--copper-ink` | `#8A4528` | Copper text that must pass AA | on paper | 6.19 |
| `--copper-soft` | `#F4E4D8` | Attention surface | copper-ink on soft | 5.72 |
| `--ok` | `#376A4F` | Verified / open access text | on ok-soft | 5.32 |
| `--ok-soft` | `#E3EFE5` | Verified surface | — | — |
| `--bad` | `#9E3D35` | Error text | on bad-soft | 5.29 |
| `--bad-soft` | `#F4E2DE` | Error surface | — | — |
| `--warn` | `#7C5810` | Deadline / caution text | on warn-soft | 5.38 |
| `--warn-soft` | `#F4EAD2` | Caution surface | — | — |
| `--info` | `#35647A` | Informational text | on info-soft | 5.48 |
| `--info-soft` | `#E4EEF3` | Informational surface | — | — |
| `--focus` | `#A65C3B` | Focus ring on paper | on paper | 4.35 (non-text, 3:1 required) |
| `--focus-on-dark` | `#E8C9A8` | Focus ring on tide | on tide | 8.32 |

**Rules**

- Copper `#A65C3B` is **never** used for small text on paper (4.35 < 4.5). Use `--copper-ink` for text, `--copper` for rules, dots and large numerals.
- `--rule` is decorative. Any boundary that communicates a control (input, button, tab, focus) uses `--rule-strong` or the focus colour.
- Semantic colours are text-on-soft pairs. Do not put `--ok` text on `--paper` if a softer alternative exists; the pairs above are the tested combinations.
- No gradients, no glass, no glow, no coloured shadows.

### 2.2 Dark theme (“reading lamp”)

| Token | Hex | Role |
|---|---|---|
| `--paper` | `#0F1C1E` | Page ground |
| `--sheet` | `#16282B` | Overlay surface |
| `--wash` | `#1C3134` | Hover/selected |
| `--ink` | `#EDF2EC` | Primary text (15.36 on paper) |
| `--ink-2` | `#C6D2CD` | Secondary (11.20) |
| `--muted` | `#A3B3B0` | Metadata (7.99) |
| `--rule` | `#2C4347` | Hairline |
| `--rule-strong` | `#6F8582` | Control boundary |
| `--tide` | `#0A1719` | Rail |
| `--teal` | `#7FC6C4` | Links/action (8.94 on paper) |
| `--teal-soft` | `#1B383B` | Selected surface (6.43) |
| `--copper` | `#D69A78` | Accent rule/dot |
| `--copper-ink` | `#E8B396` | Copper text (9.39 on paper) |
| `--copper-soft` | `#3A2821` | Attention surface (7.52) |
| `--focus` | `#E3A57F` | Focus ring |
| `--rail-ink` | `#EDF2EC` | Rail text (16.11 on rail) |
| `--rail-muted` | `#A9BDBB` | Rail secondary (9.29 on rail) |

Dark mode is a “reading lamp”, not pure black: the ground keeps a green-teal cast, the ink is warm off-white, and copper remains the signal. If dark mode is deferred, remove the theme toggle rather than ship a half-theme.

### 2.3 Rail palette (both themes)

| Token | Light | Dark | Role |
|---|---|---|---|
| `--rail-bg` | `--tide` `#14353C` | `#0A1719` | Spine |
| `--rail-ink` | `#EEF3ED` | `#EDF2EC` | Labels, active item |
| `--rail-muted` | `#A9BDBB` | `#A9BDBB` | Inactive labels |
| `--rail-rule` | `#2E4B50` | `#223A3E` | Group rules |
| `--rail-active` | `#D08A62` | `#D69A78` | 3 px active bar; never text |

---

## 3. Typography

### 3.1 Families

```css
--font-display: "Iowan Old Style", "Palatino Linotype", "Book Antiqua",
                 Georgia, "Times New Roman", serif;
--font-reading: Georgia, "Iowan Old Style", "Palatino Linotype",
                 "Times New Roman", serif;
--font-ui: "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system,
            "Helvetica Neue", Arial, sans-serif;
--font-mono: "Cascadia Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
```

No web fonts, no external requests. `--font-display` is for page titles, feed titles and rail headings; `--font-reading` is for abstracts and citations; `--font-ui` is everything interactive; `--font-mono` is for DOIs and identifiers only.

### 3.2 Scale

| Token | Size | Line height | Use |
|---|---|---|---|
| `--text-display` | `clamp(2.25rem, 1.5rem + 2.2vw, 2.75rem)` | 1.05 | Page title (“For You”) |
| `--text-h1` | `2rem` / 32 px | 1.15 | Section lead, empty-state heading |
| `--text-h2` | `1.625rem` / 26 px | 1.2 | Rail module heading, modal heading |
| `--text-h3` | `1.375rem` / 22 px | 1.25 | Feed title desktop |
| `--text-h3-sm` | `1.1875rem` / 19 px | 1.28 | Feed title mobile |
| `--text-h4` | `1.125rem` / 18 px | 1.3 | Subsection |
| `--text-body` | `0.9375rem` / 15 px | 1.6 | UI body, descriptions |
| `--text-reading` | `1rem` / 16 px | 1.65 | Abstract, citation text |
| `--text-ui` | `0.84375rem` / 13.5 px | 1.45 | Nav, controls, authors |
| `--text-small` | `0.78125rem` / 12.5 px | 1.45 | Venue/date, secondary metadata |
| `--text-micro` | `0.6875rem` / 11 px | 1.35 | Small caps labels, provenance kicker |

Letter spacing: display `-0.02em`; h1-h2 `-0.015em`; feed title `-0.01em`; small caps `+0.08em`; body `0`.

### 3.3 Typographic rules

- Maximum reading measure: `72ch` for abstracts, `74ch` for descriptions. Titles may run to `38ch` (about 3 lines at desktop).
- Feed title: serif, weight 600, never all caps, never underlined until hover/focus.
- Authors: sans, weight 500, `--ink-2`; followed authors append a quiet `Following` in `--teal` small caps, not a pill.
- Venue/date: sans, `--muted`; use a middle dot separator.
- Small caps: uppercase, 11 px, 0.08em tracking, `--muted`; never use for long phrases.
- Do not justify text. Do not use fake small caps via `font-variant` on serif if the fallback lacks it; use uppercase + tracking.

---

## 4. Spacing, layout and grid

### 4.1 Spacing scale

```css
--space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
--space-5: 20px; --space-6: 24px; --space-7: 32px; --space-8: 40px;
--space-9: 56px; --space-10: 72px; --space-11: 96px;
```

Use only these values (or halves for optical alignment). No arbitrary 13/17/23 px paddings.

### 4.2 Shell

```css
--rail-w: 248px;
--context-w: 300px;
--header-h: 56px;
--content-max: 1240px;
--gutter: clamp(20px, 3vw, 40px);
--feed-measure: 74ch;
```

- Desktop: `rail 248px | main` with `main` a centred column of `feed minmax(0,1fr) + 36px gap + context 300px`, max width 1160-1200 px inside the gutters.
- The feed column should land between 640 and 780 px at 1280-1440 px. If it exceeds 800 px, increase the gutter or cap the feed measure; do not let titles run 100+ characters.
- Tablet: context collapses first, then the rail becomes a drawer.
- Mobile: one column; context becomes a sheet/accordion; no horizontal scroll.

### 4.3 Breakpoints

| Name | Width | Behaviour |
|---|---|---|
| Wide | ≥1280 px | Full three-region layout |
| Desktop | 1180-1279 px | Full layout, slightly reduced gutters; context 288 px |
| Compact | 1024-1179 px | Rail + feed; context becomes a horizontal “Context” strip above the feed |
| Tablet | 900-1023 px | Rail becomes a drawer; context strip collapses into a disclosure |
| Mobile | 640-899 px | Single column; utility bar compresses; context sheet |
| Small | <640 px | Full-width drawer; 16 px page padding; 19 px feed titles |
| Tiny | <400 px | Hide non-essential labels; preserve all actions via overflow |

Use `min-width` media queries where possible, or a small set of `max-width` overrides. Do not create a breakpoint per component.

---

## 5. Borders, radii, shadows

```css
--radius-0: 0;        /* page content, feed rows, rail modules */
--radius-control: 3px;/* buttons, inputs, chips */
--radius-overlay: 6px;/* modal, popover, toast */
--radius-round: 999px;/* avatar, status dot only */

--border-hairline: 1px solid var(--rule);
--border-strong: 1px solid var(--rule-strong);
--border-focus: 2px solid var(--focus);

--shadow-popover: 0 6px 18px rgba(20, 53, 60, .12);
--shadow-overlay: 0 18px 48px rgba(20, 53, 60, .18);
```

Rules:

- No shadow on feed rows, cards, nav or rail modules.
- No radius on feed rows or page sections. Controls get 3 px; overlays 6 px.
- A 1 px rule is a separator, not a box. Do not draw a border around every group.
- Focus rings are 2 px with 2 px offset; on the tide rail use `--focus-on-dark`.

---

## 6. Component specifications

### 6.1 Left rail (Contents)

| Property | Value |
|---|---|
| Width | 248 px desktop; 220 px at 1024-1179 |
| Background | `--rail-bg`; text `--rail-ink` |
| Padding | 24 px 14 px 18 px |
| Wordmark | 20 px display serif; optional 24 px mark; no tagline in the rail |
| Group label | 11 px small caps, `--rail-muted`, 10 px inline padding |
| Item | 44 px min-height; 18 px icon; 11 px gap; 13.5 px sans; radius 0-3 px |
| Hover | `rgba(255,255,255,.06)`; no movement |
| Active | 3 px `--rail-active` left bar; `--rail-ink`; font-weight 600; no filled block |
| Disabled “Soon” | `--rail-muted` at 60% opacity; `aria-disabled="true"`; cursor `not-allowed`; `Soon` text, not a pill |
| Foot | Settings, theme, account; separated by `--rail-rule`; 12 px labels |

The rail is a table of contents, not a button stack. No rounded cards around groups.

### 6.2 Utility bar

| Property | Value |
|---|---|
| Height | 56 px; sticky; background `--paper` with a 1 px bottom rule |
| Left | Breadcrumb / page context, 12.5 px |
| Centre/right | Search (min 320 px, max 520 px), Add paper, notifications (when real), profile |
| Search | 40 px tall; 1 px `--rule-strong`; radius 3 px; search icon 16 px; placeholder 13.5 px |
| Icon button | 36×36 px minimum; 18 px icon; tooltip via `title` and accessible name |
| Sticky behaviour | `scroll-margin-top: calc(var(--header-h) + 16px)` on anchored headings |

On the homepage, do not repeat the product wordmark in both the rail and the utility bar. The rail owns identity.

### 6.3 Page head

```
RESEARCH HOME                         [Refresh] [Personalise]
For You
Recent work matched to your research terms and the researchers you follow.
────────────────────────────────────────────────────────────────────────
Based on “term one”, “term two” · 4 researchers followed · Edit
```

- Eyebrow: 11 px small caps, `--muted`, 0.08em.
- Title: `--font-display`, `--text-display`, `--ink`, max 20ch.
- Deck: `--text-body`, `--ink-2`, max 68ch.
- Actions: secondary button + text link, aligned to the title baseline.
- Rule: 1 px `--rule`, 20 px below.
- Interest line: 12.5 px, `--muted`; quoted terms in `--ink-2`; “Edit” is a real link.

### 6.4 Feed toolbar and filters

- Tabs: text buttons 13.5 px, 40 px min-height, 1 px transparent bottom border; active: `--ink` + 2 px `--copper` bottom rule; inactive `--muted`; hover `--ink`.
- No pill background. No segmented control with a sliding thumb.
- Filter input: 36 px, max 280 px, 1 px `--rule-strong`, radius 3 px; only on desktop; icon-only on mobile with an expanding field.
- Result count: 12.5 px `--muted`, right-aligned on desktop, below tabs on mobile.

### 6.5 Publication row

Anatomy, top to bottom:

1. **Kicker** — 11 px small caps, `--muted` or `--teal` for “Following”.
   `FOLLOWING` · `TOPIC MATCH` · `BROAD RECENT` · `REVIEW`
2. **Title** — `--font-display`, `--text-h3`, 600, `--ink`, 1.25 line-height, max 3 lines. The whole title is the link to the publication. No underline at rest.
3. **Authors** — 13.5 px, `--ink-2`; first three + “et al.”; followed authors get a `Following` suffix.
4. **Venue/date** — 12.5 px `--muted`: `The Journal of … · 2026`. Open access is a text token `OPEN ACCESS` in `--ok`, not a pill.
5. **Abstract** — `<details>` with `Abstract` summary; 16 px Georgia, 1.65, max 72ch; 2-line preview if collapsed design uses a preview. Do not duplicate the full abstract in the DOM twice.
6. **Action row** — 36 px height; text buttons separated by a 1 px `--rule` or 16 px gap. Primary `Save`; secondary `Open`, `Cite`; overflow `Add to project` (disabled until Phase 3).
7. **Provenance** — 11.5 px `--muted`: `OpenAlex · DOI 10.xxxx/xxxx · retrieved 9 Dec 2026`. DOI uses `--font-mono` at 11.5 px and is a link.

Row spacing: 24 px top, 24 px bottom; 1 px top rule; no bottom rule on the last row. Hover: `--wash` at 40% or none; do not lift the row.

Title link focus: 2 px `--focus` ring, 2 px offset; do not rely on colour change alone.

### 6.6 Buttons

| Variant | Rest | Hover | Active | Disabled |
|---|---|---|---|---|
| Primary | `--teal` bg, `#FFFFFF` text, 3 px radius, 36 px | `--teal-ink` bg | `--tide` bg | 45% opacity, no pointer |
| Secondary | transparent, 1 px `--rule-strong`, `--ink` | `--wash` bg | `--wash` + `--rule-strong` | 45% opacity |
| Tertiary/text | transparent, `--teal`, underline on hover | `--teal-ink` | `--teal-ink` | `--muted` |
| Destructive | transparent, `--bad` text | `--bad-soft` bg | `--bad-soft` + border | 45% opacity |
| Icon | 36×36, 1 px transparent | `--wash` | `--wash` | 45% |

Primary button text is 13.5 px, weight 600, 0.01em. No uppercase buttons. No pill buttons except status chips.

### 6.7 Status and metadata tokens

- `OPEN ACCESS`: text-only, 10.5 px, `--ok`, uppercase, 0.06em.
- `FOLLOWING`: text-only, 10.5 px, `--teal`, uppercase.
- `SOON`: text-only, 10 px, `--muted`, uppercase, 0.08em; paired with `aria-disabled`.
- `RETRACTED` (if ever displayed): `--bad`, with a text explanation; the current feed filters retracted works, so this is a safety state, not normal content.
- Chips are allowed only for **interactive** filters or author follow controls; metadata uses text, not chips.

### 6.8 Right rail module

```
YOUR RESEARCH TERMS                         Edit
“term one”                                  →
“term two”                                  →
────────────────────────────────────────────
RESEARCHERS TO FOLLOW
A. Rao · Institution              [Follow]
...
```

- No card. 1 px top rule; 16 px top padding; 24 px between modules.
- Label: 11 px small caps `--muted`.
- Heading: 17-18 px display serif, `--ink`.
- Row: 44 px min-height; 1 px dashed `--rule` between rows; name 13.5 px; institution 12 px `--muted`; action 32 px.
- Module actions: text links “Edit”, “View all”, not buttons unless the action is primary.
- Sticky rail: `position: sticky; top: calc(var(--header-h) + 24px)`; max-height `calc(100vh - var(--header-h) - 48px)`; overflow auto only if needed.

Modules allowed: terms, collaboration (authorised only), researchers to follow, deadlines (non-empty only), about this feed. No KPI strip.

### 6.9 States

**Loading**

- 3-5 skeleton rows using the same rule geometry: a 10 px kicker bar, a 22 px title bar (70% width), a 13 px author bar (40%), a 1 px footer.
- Static blocks with `--wash`; no shimmer. `aria-busy="true"` on the feed region; visually hidden “Loading research feed”.
- Do not show a spinner inside a card.

**Empty**

- Serif heading 26 px, one sentence 15 px `--ink-2`, one primary action.
- Distinguish “provider returned nothing” from “no match”; both are honest.
- No illustration. A single hairline rule frames the state.

**Error**

- Inline notice above the feed: 1 px left border 3 px `--bad`, `--bad-soft` background, 14 px text, retry button.
- If cached results exist, show them below with a `CACHED` label and timestamp.
- If not, the feed area shows the empty/error state; never fabricate rows.

**Stale**

- A quiet inline line, not a banner: `Showing cached results from 9 Dec, 08:14.` + `Retry`.
- `--warn` text on `--warn-soft` only if action is required; otherwise `--muted`.

**Refreshing**

- Button becomes `Refreshing…` with `aria-disabled`; the feed keeps its scroll position; no layout shift.
- Cooldown: button title or helper text `Available in 12 min`; do not disable silently.

### 6.10 Cite modal

- Width 520 px desktop, full-width sheet at <640 px.
- Heading: `Cite this work` in display serif 26 px.
- Citation block: 16 px Georgia, 1.65, `--ink`, selectable; `--sheet` background; 1 px `--rule`.
- Buttons: `Copy citation` primary, `Close` secondary.
- Caveat: `Generated from OpenAlex metadata. Verify authors, venue and year before use.` 12 px `--muted`.
- If metadata is insufficient, explain which field is missing; do not generate a partial citation silently.
- Focus trap; restore focus to the `Cite` button; `Esc` closes.

### 6.11 Search

- Global search: placeholder `Search literature, authors or DOI`; `Enter` submits; minimum 2 characters; error toast for 1 character.
- Feed filter: placeholder `Filter this feed`; filters loaded rows by title/author/venue; `Enter` hands the phrase to global search.
- Search is not an AI chat box. No sparkle icon, no “Ask AI” label.

### 6.12 Icons

- 24×24 viewBox; stroke 1.5-1.65; round caps/joins; no fills except status dots.
- Render at 18 px in nav, 16 px inline, 20 px in action rows.
- One icon per meaning. Do not mix filled and outline icons in the same surface.
- Decorative icons `aria-hidden="true"`; icon-only buttons require `aria-label`.
- No emoji as interface icons.

### 6.13 Motion

- 120-180 ms, `ease-out` for hover/press; 200-240 ms for overlays.
- No parallax, no auto-playing carousels, no shimmer.
- `@media (prefers-reduced-motion: reduce)`: remove transforms, transitions and the route progress animation; keep instant state changes.
- Page transitions: optional 120 ms opacity; never block interaction.

---

## 7. Accessibility standard (WCAG 2.2 AA)

| Requirement | Implementation |
|---|---|
| 1.4.3 Contrast | All text pairs ≥4.5:1; large text ≥3:1; copper large/rule only |
| 1.4.4 Resize text | Layout survives 200% text zoom; no clipped labels |
| 1.4.10 Reflow | 320 px width, no horizontal scroll; tables reflow |
| 1.4.11 Non-text contrast | Control borders and focus rings ≥3:1 |
| 1.4.12 Text spacing | No fixed heights on text containers; line-height ≥1.5 for body |
| 2.1.1 Keyboard | Every action reachable; no keyboard trap |
| 2.4.3 Focus order | DOM order matches visual order |
| 2.4.7 Focus visible | 2 px ring, 2 px offset; visible on tide and paper |
| 2.4.11 Focus not obscured | `scroll-margin-top`; sticky header accounted for |
| 2.5.8 Target size | ≥24×24 CSS px; 44×44 for primary mobile actions |
| 3.2.2 On input | No surprise navigation on select/typing |
| 3.3.1 Error identification | Inline text, not colour alone |
| 4.1.2 Name/role/value | Buttons, tabs, disclosures, modals correctly labelled |
| 4.1.3 Status messages | `role="status"` / `aria-live="polite"` for save, follow, refresh |

Additional: skip link; landmarks (`header`, `nav`, `main`, `aside`); one `h1` per page; `aria-current="page"` on the active nav; `aria-expanded` on drawers/disclosures; focus trap and restore in modals; `aria-busy` on the feed while loading; accessible names for icon buttons.

---

## 8. Content and voice

- Calm, precise, academic. No exclamation marks, no “supercharge”, no “AI-powered”.
- Prefer verbs: “Save to library”, “Follow”, “Open”, “Cite”, “Refresh”.
- State limitations plainly: “Coverage varies by field”, “Author identity comes from OpenAlex and is not independently verified.”
- Never invent a metric. If a number is shown, name its source and time window.
- Dates: `9 Dec 2026` for publication; `9 Dec 2026, 14:05` for retrieval.
- Empty states: say what is missing and what the user can do; never blame the user.
- Future features: `Soon` + a one-line reason; no teaser buttons that do nothing.

---

## 9. What this replaces

| Current token/pattern | New token/pattern | Reason |
|---|---|---|
| `--bg #F1F5F6` (Evidence Desk) | `--paper #F5EFE3` | Warm parchment direction |
| `--panel #FFFFFF` | `--sheet #FCF8EF` | Paper, not white plastic |
| `--brand #0F626B` | `--teal #155E63` | Slightly deeper, warmer |
| `--accent #C76B4D` | `--copper #A65C3B` + `--copper-ink #8A4528` | Muted copper, AA-safe text |
| `--rail #15313A` | `--tide #14353C` | Keep the spine, warm it |
| `--radius 10px` | `--radius-0` content, `3px` controls | Remove the rounded-card look |
| `--shadow` on cards | No shadow on content; overlay only | Editorial restraint |
| Constantia/Cambria/Georgia mix | One display + one reading stack | Consistency |
| KPI strip in rail | No KPI strip; terms/researchers/deadlines | Feed-first |
| “Recent works” tab | “For You” + “Following” | Product identity |

---

## 10. Implementation notes for Phase 2

1. **One token block.** Delete the Atlas/research-index/Evidence-Desk palettes and define the light/dark tokens once. Keep a short migration comment mapping old names if helpful.
2. **One feed CSS section.** Remove the duplicate `.feed-*` rules at `style.css:631-718` and keep the final editorial layer, rewritten against the new tokens.
3. **Do not restyle unrelated modules.** The new tokens will cascade; audit auth, modal, table and form surfaces after the swap and fix only regressions caused by the token change.
4. **No new dependency.** The design is implementable in plain CSS. If the owner approves React later, the tokens and component specs port directly.
5. **Dark mode.** Implement both theme token sets in the same block; test at least the home, modal, search and empty states.
6. **Motion.** Respect `prefers-reduced-motion`; remove the progress-bar animation for reduced motion.
7. **Verification.** Capture 1440/1024/768/360 screenshots; run axe or equivalent; check contrast pairs with a script; test keyboard-only and 200% zoom.

---

## 11. Approval points

1. Accept the warm parchment/tide/teal/copper palette, or keep the current cool Evidence Desk surfaces?
2. Accept the single serif display + Georgia reading pairing, or keep the current Cambria-only reading face?
3. Accept “no KPI strip” on Home?
4. Accept the “Coming next” disabled nav group?
5. Maintain dark mode in the first implementation, or defer it?

Recommended: accept the palette and type pairing; remove the KPI strip; keep a compact “Coming next” group; maintain dark mode.
