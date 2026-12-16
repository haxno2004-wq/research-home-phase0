# Researca Shell v4 — Complete New Design Concept

**Status:** design concept (not yet approved for implementation)  
**Scope:** whole application shell — tokens, masthead, left rail, page header, content grammar, components, states, responsive  
**Format:** text specification — implementable without screenshots  
**Research basis:** Elicit (protocol-driven review, source-grounded, table/screening), Connected Papers (spatial similarity graphs, node-link), SciSpace (chat-with-PDF, side-by-side reading/extraction), Semantic Scholar (semantic search), Are.na (channel-based visual research), Linear (keyboard-first, collapsible sidebar, Cmd+K), 2026 dashboard trends (progressive disclosure, high-density expert interfaces, quiet chrome, one accent)

---

## 1. Design thesis — "The Atlas Workspace"

Researca is not a SaaS dashboard. It is a **private research environment** where a researcher moves between three modes:

| Mode | What the user is doing | Shell behaviour |
|---|---|---|
| **Discover** | Finding and screening literature | Wide list/table surface, progressive filters, source-provenance row |
| **Read & extract** | Reading papers, taking notes, comparing claims | Split canvas: document on one side, notes/extraction table on the other |
| **Write & submit** | Drafting manuscripts, tracking journal selection, submission status | Kanban-style pipeline rail + long-form editor canvas |

The shell must **get out of the way** when the user is reading/writing, and **surface controls** when the user is discovering/organizing. One accent colour, quiet chrome, no fake metrics, no KPI tiles, no decorative cards.

---

## 2. Visual direction — "Quiet ink" (new custom direction)

A single cohesive palette. No gradients, no glass, no glow, no coloured shadows. Light theme first; dark theme is a true inverse (reading lamp), not an afterthought.

### 2.1 Light theme tokens

| Token | Hex | Role | Contrast note |
|---|---|---|---|
| `--paper` | `#F7F3EC` | Page ground (warm off-white paper) | ground |
| `--sheet` | `#FFFFFF` | Bounded surface: modal, popover, search overlay | ink on sheet = 21:1 |
| `--wash` | `#EDE7DC` | Hover row, selected item, table head | muted on wash ≈ 5:1 |
| `--ink` | `#14212A` | Primary text, headings | ink on paper ≈ 16:1 |
| `--ink-2` | `#4A5A65` | Secondary text, author names, metadata | ≈ 7:1 |
| `--muted` | `#7A8A94` | Labels, provenance kicker, empty-state helper | ≈ 4.8:1 |
| `--rule` | `#D8CCB8` | Decorative hairline (non-text) | — |
| `--rule-strong` | `#B5A38F` | Input borders, tab boundaries, essential rules | on paper ≈ 3.6:1 |
| `--tide` | `#0E2A38` | Left rail spine, masthead shadow | rail ink on tide ≈ 15:1 |
| `--tide-deep` | `#0A1E28` | Rail foot, pressed state | — |
| `--teal` | `#0E6B64` | Links, primary actions | teal on paper ≈ 7:1 |
| `--teal-ink` | `#0A524D` | Link hover/pressed, teal text on soft | on teal-soft ≈ 8:1 |
| `--teal-soft` | `#E2F0EF` | Selected filter, quiet evidence surface | — |
| `--copper` | `#A65C3B` | Attention dot, active rule, large accent numeral | on paper ≈ 4.35 (large/rule only — never small text) |
| `--copper-ink` | `#8A4528` | Copper text that must pass AA | on paper ≈ 6.2 |
| `--copper-soft` | `#F4E4D8` | Attention surface | copper-ink on soft ≈ 5.7 |
| `--ok` | `#376A4F` | Verified / open-access text | on ok-soft ≈ 5.3 |
| `--ok-soft` | `#E3EFE5` | Verified surface | — |
| `--bad` | `#9E3D35` | Error text | on bad-soft ≈ 5.3 |
| `--bad-soft` | `#F4E2DE` | Error surface | — |
| `--warn` | `#7C5810` | Deadline / caution text | on warn-soft ≈ 5.4 |
| `--warn-soft` | `#F4EAD2` | Caution surface | — |
| `--focus` | `#A65C3B` | Focus ring on paper | 3:1 non-text minimum |
| `--focus-on-dark` | `#E8C9A8` | Focus ring on tide | — |

### 2.2 Dark theme tokens ("reading lamp")

| Token | Hex | Role |
|---|---|---|
| `--paper` | `#0F1C1E` | Page ground |
| `--sheet` | `#16282B` | Modal / popover surface |
| `--wash` | `#1C3134` | Hover / selected |
| `--ink` | `#EDF2EC` | Primary text |
| `--ink-2` | `#C6D2CD` | Secondary text |
| `--muted` | `#A3B3B0` | Metadata, labels |
| `--rule` | `#2C4347` | Hairline |
| `--rule-strong` | `#6F8582` | Control boundary |
| `--tide` | `#0A1719` | Rail spine |
| `--teal` | `#7FC6C4` | Links / actions |
| `--copper` | `#D69A78` | Attention dot / active rule |
| `--focus` | `#E3A57F` | Focus ring |

**Rule:** Copper is never used for small text on paper (4.35 < 4.5 AA). Use `--copper-ink` for text, `--copper` for rules, dots, and large numerals only. `--rule` is decorative; any boundary that communicates a control uses `--rule-strong` or `--focus`.

### 2.3 Typography (no web fonts, no external requests)

| Token | Stack | Size / line | Use |
|---|---|---|---|
| `--font-display` | "Iowan Old Style", "Palatino Linotype", Georgia, serif | clamp(2rem, 1.4rem + 2vw, 2.75rem) / 1.05 | Page title, section eyebrow, feed titles |
| `--font-reading` | Georgia, "Iowan Old Style", serif | 1rem / 1.65 | Abstracts, citations, long-form reading |
| `--font-ui` | "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif | 0.84375rem / 1.45 | Nav, controls, authors, metadata, buttons |
| `--font-mono` | "Cascadia Mono", ui-monospace, Consolas, monospace | 0.78125rem / 1.45 | DOIs, identifiers only |

**Hierarchy:** Display serif for editorial roles (page title, feed titles, rail headings). Sans UI for everything interactive. Mono only for DOIs/identifiers. Feed title weight 600, never all-caps, never underlined until hover/focus. Max reading measure 72ch for abstracts; 74ch for descriptions; titles max 38ch (~3 lines desktop).

### 2.4 Spacing, radius, elevation

| Token | Value | Use |
|---|---|---|
| `--space-1` | 4px | Tight control spacing |
| `--space-2` | 8px | Field label to input |
| `--space-3` | 12px | Card/component internal padding |
| `--space-4` | 16px | Section gap, component margin |
| `--space-5` | 24px | Page section gap |
| `--space-6` | 32px | Major landmark gap |
| `--radius-0` | 0 | Editorial surfaces (feed rows, paper cards) |
| `--radius-1` | 3px | Controls, chips, buttons, inputs |
| `--radius-2` | 6px | Overlays, modals, popovers |
| `--shadow-1` | overlays only | Modals, popovers, search dropdown |
| `--shadow-0` | none | Page content, feed rows, rails — never shadow page content |

---

## 3. Shell anatomy

### 3.1 Masthead (sticky, 64px, full width)

Left to right:
1. Skip-to-content link (visually hidden until focus)
2. Brand wordmark: **"Researca"** (serif display, `--ink`, no HAXNO branding — HAXNO is parent company only, legal copy)
3. Global search input: placeholder "Search literature by title, author, topic or DOI", `aria-label`, `Enter` submits, `Esc` clears, `/` focuses globally when not in an input
4. "Add paper" button (teal, primary, icon + text on desktop, icon-only collapsed rail)
5. Theme toggle (icon button, aria-label, stores `rh_theme` in localStorage)
6. Profile avatar (initials, `--tide` background) → profile menu (Profile & settings, Admin — hidden unless `is_admin`, Sign out)

**Not in masthead:** notifications, messages, Command Center link (`127.0.0.1:8501` developer link removed — see finding P0-7/P0-6). Notifications and messages only appear when backed by real endpoints.

### 3.2 Left rail (tide spine, collapsible)

- **Desktop (≥1024px):** Fixed 260px rail. Top: workspace switcher or logo + brand. Primary create action ("+ New manuscript", "+ Import paper"). Labeled collapsible groups: **Workspace** (Research home, My library, Saved, Documents), **Coming next** (Discover, My projects, Collaborations, Manuscript studio, Research intelligence, Publishing, Journal selection — each with visible "Soon" tag, `aria-disabled`, honest tooltip explaining it is not yet implemented). Bottom-pinned: Settings, Sign out.
- **Collapsed state (keyboard shortcut or click border):** 72px icon rail, labels as tooltips, state saved in `localStorage` across reloads.
- **Mobile (<768px):** Hidden by default; hamburger opens a full-height drawer overlay. Masthead wordmark shortens to icon mark but remains identifiable.
- **Row anatomy:** 44px touch target, 0–3px radius, active state = 3px copper left rule + ink text (no filled pill), small-caps group labels.

### 3.3 Page header (per view)

Pattern: eyebrow (serif small-caps, `--muted`) → h1 (serif display, `--ink`) → one-line description (`--ink-2`) → optional primary action (teal button) aligned right on desktop, stacked below on mobile.

Example (Research home): eyebrow "For You" → h1 "Research Home" → description "Recent OpenAlex works ranked by your saved research terms when available." → "Refresh feed" button.

### 3.4 Content surface grammar

**Feed / list grammar (primary surface):**
- Unboxed rows: top hairline (`--rule`) only, generous padding, no panel background, no border radius, no shadow, no hover lift
- Row internal order: type + open-access badge + venue + year (top muted line) → serif title (22px, `--ink`, max 38ch) → authors (`--ink-2`) → abstract disclosure ("…read abstract") → footer actions: Open / Cite / Save / Saved / Add to project
- "Add to project" shows as unavailable with a reason ("Projects coming soon — save to library first") until the project model exists. Never a dead button.
- Saved state: "Saved" with check mark when item is in library; "Save" otherwise.
- Empty state: serif heading + one honest sentence + one real action. No empty card.
- Loading: inline skeleton rows in the same unboxed grammar; no spinner overlay on page content.

**Split canvas (Read & extract mode):**
- Left (60%): paper text / PDF viewer surface
- Right (40%): notes panel + extraction table (fields: population, intervention, sample size, outcome; each with quote/figure backing)
- Divider is draggable; canvas scrolls independently

**Kanban pipeline (Write & submit mode):**
- Columns: Idea → Literature review → Manuscript draft → Internal review → Journal selection → Preparing submission → Submitted → Under review → Revision requested → Accepted → Published
- Each column header shows real count (server-backed, never faked). Cards show manuscript title, last edited, journal target (server-backed only).
- Drag between columns triggers server-side status change + paper_events record (actor = authenticated user).

---

## 4. Components

| Component | Anatomy | States | Empty / error behaviour |
|---|---|---|---|
| Search input | Field + magnifier icon + clear (`×`) on focus with text | idle, focus (`--rule-strong` border + `--focus` ring), loading, error | Error: `--bad` left border + helper text "--bad-soft" background |
| Feed row | Hairline top, title, authors, meta, action footer | idle, hover (`--wash`), selected, saved, unavailable | Error row: `--bad` accent on action button only |
| Action button | Teal primary (`--teal` bg, `--brandInk` text), ghost secondary, danger (`--bad`) | idle, hover (brightness 1.08), active (translateY 1px), disabled (opacity 0.55) | Disabled shows reason tooltip |
| Badge | Pill, `--radius-1`, `--font-ui` 11px, uppercase 0.08em letter spacing | open-access (`--ok-soft` bg, `--ok` text), verified, preprint, retracted (`--bad-soft`/`--bad`) | — |
| Modal | `--sheet` bg, `--radius-2`, `--shadow-1`, focus trap, Esc closes | open, closing | — |
| Toast | Bottom-right, `--sheet` bg, `--rule-strong` left accent, auto-dismiss 5s | success, warning, error | — |
| Progress / cooldown | Inline text under button ("Refresh available in 14 min") | counting down, ready | — |

---

## 5. States (first-class)

| State | Visual treatment | Copy tone |
|---|---|---|
| Loading | Skeleton rows / inline spinner only inside modal | "Loading…" (never fake content) |
| Empty | Serif heading + one sentence + one real action | "No papers recorded yet. Add a paper to start your pipeline." |
| Error | `--bad` text on `--bad-soft` surface, retry action | Honest, no blame, links to docs where relevant |
| Unavailable | `--muted` text, disabled control, reason tooltip | "Projects coming soon — save to library first." |
| Signed-out | Sign-in form centered, split-screen gradient panel (existing sign-in page) | Private workspace messaging |
| Permission-denied | 401/403 gate page linking to `/signin?next=...` | "Sign in as the owner, then return to this address." |

**Honesty rules:** Never present fake users, revenue, analytics, papers, or stats as real. Demo rows flagged `DEMO DATA — NOT REAL`. Similarity scores are not plagiarism verdicts.

---

## 6. Responsive behaviour

| Breakpoint | Shell | Content |
|---|---|---|
| **360px** | Rail drawer (hamburger), masthead = icon mark + menu + profile, search full width below masthead | Single column, feed rows full width, split canvas stacks (notes below document) |
| **768px** | Rail collapses to 72px icons (tooltips), masthead shortened wordmark | Feed + rail side by side if rail expanded; split canvas 50/50 |
| **1024px** | Rail 260px fixed, labels visible | Feed 72ch max reading measure, rail 308px |
| **1200px+** | Rail 308px | Wide canvas, split canvas 60/40, Kanban columns side by side |

**Reduced motion:** All transform-only transitions; no opacity fades on panels; respects `prefers-reduced-motion`.

---

## 7. Keyboard & accessibility

| Interaction | Behaviour |
|---|---|
| `/` | Focuses global search when not in an input |
| `Cmd+K` / `Ctrl+K` | Opens command palette (Phase 2) — navigate views + actions |
| `Esc` | Closes modals, popovers, search dropdown |
| `Tab` | Visible focus ring (`--focus` / `--focus-on-dark`), logical order: skip → masthead → rail → content → footer |
| `Enter` on search | Submits query |
| Screen readers | `aria-current` on active nav, `aria-busy` on transitions, `aria-label` on icon buttons, `aria-expanded` on collapsible rail |
| Colour | Text pairs ≥ 4.5:1, non-text ≥ 3:1, never colour alone for status (labels + icons + colour) |

---

## 8. What to explicitly reject

- KPI tiles / metric strips above the feed (violates "feed is the page")
- Rounded shadowed cards as default row layout (current `style.css:1548–1554` defect)
- Bento grids of equal-weight containers (destroys information hierarchy)
- Forced dark mode or half-finished dark theme
- Developer links (`http://127.0.0.1:8501`) in the shipped menu
- Fake invitations, counts, metrics, or papers
- Web fonts, external requests, build steps, native dependencies
- `0.0.0.0` binding in local development (loopback only)

---

## 9. Files that change when implemented

| File | Scope of change |
|---|---|
| `research_hub/static/style.css` | Replace three stacked token layers with one token block; remove late component overrides; add masthead, rail, feed-row, split-canvas, state components |
| `research_hub/static/index.html` | Restore SPA shell with all `app.js` startup IDs; remove developer Command Center link; add announce banner inside shell |
| `research_hub/static/app.js` | Shell wiring: rail collapse, search focus, theme, route transitions (`aria-busy`), feed row renderer, state components |
| `research_hub/static/signin.html/css/js` | Keep existing sign-in page (already v0.14.1); align tokens to new palette |
| `research_hub/app.py` | No shell change needed; version bump only |

---

## 10. Phased implementation plan

| Phase | Scope | Regression risk |
|---|---|---|
| **Shell-only** | One token block, masthead, collapsible rail, page header, responsive breakpoints, state grammar | High — delete dead CSS layers in one commit; do not append another override block |
| **Page-level** | Apply row grammar to feed, portfolio, papers, documents | Medium — per-route state |
| **Nav expansion** | Wire "Coming next" items to real routes or honest unavailable states | Low if server-gated |
| **Command palette** | `Cmd+K` / `Ctrl+K` navigate views + actions | Low |
| **Dark theme** | Full light/dark pair set | Low |

Suggested commit style: `Phase 0: shell v4 — <direction> design direction (v0.14.3)`

---

## Decision needed

Approve this **Quiet ink / Atlas Workspace** direction? On approval I will create an implementation worktree/branch and begin Phase 1 (shell-only), verifying at 360 / 768 / 1024 / 1280 with keyboard, focus, contrast, and reduced-motion checks before touching page-level screens.
