# HAXNO Research Hub — Design Directions

**Concept 0.1 · 27 November 2026 · review artifact, not the live app**

This document records five complete interface directions for HAXNO Research Hub. Each direction includes a light and dark token system, a type and motion language, and a citation-network treatment. The interactive lab lets you compare the same components in every direction before any app code is changed.

The live app is still on the existing teal-and-paper theme. Nothing in `research_hub/` has been restyled.

---

## 1. Review the lab

The lab is standalone under `docs/design/` and uses only system fonts, inline SVG and local CSS/JS. There are no web fonts, CDNs, trackers or remote images.

**Run it**

```powershell
cd D:\OPEN\HAXNO_AI_Command_Center\docs\design
python -m http.server 8003 --bind 127.0.0.1
```

Open `http://127.0.0.1:8003/ui-lab.html`.

**What the controls do**

| Control | Purpose |
|---|---|
| Direction rail | Switches all tokens, copy and preview components between the five concepts. |
| Light / Dark | Shows the same direction in both themes. The choice is remembered locally. |
| Desktop / Tablet / Phone | Resizes the simulated app frame. Container queries adapt the app, not just the page. |
| Research Home / Literature network | Switches between the search-and-feed workspace and the graph workspace. |
| Replay motion | Replays the concept's entry sequence, including staggered cards and nodes. |
| Copy tokens | Copies the current direction/theme token block as CSS custom properties. |
| Compare cards | Shows each direction's light and dark strips side by side. |

The compare cards intentionally render light tokens even when the lab is dark; the second strip in each card shows the dark palette. The lab chrome itself follows the selected direction.

**Honesty rules in the preview**

- All titles, authors, journals and graph edges are marked as sample content.
- No citation counts, h-indexes, altmetrics or download counts are shown.
- Records that would normally carry metrics say **Metrics not shown · data unavailable**.
- The source rail says **No counts or metrics are invented in this preview.**
- The network says **Illustrative layout · sample edges, not live data** and always has a list equivalent.
- Buttons that are not wired say so in a toast instead of pretending to work.

---

## 2. Recommendation

**Lead with Atlas. Borrow Lumen's component polish and Reading Room's serif/sans typography.**

Atlas is the only direction where the citation network is a first-class workspace rather than a widget. That is the clearest product difference in a crowded literature-search market, and it gives the beta a reason to exist beyond "another search box." Its navy, parchment and copper palette also reads as scholarly without imitating an existing research platform.

The recommendation is deliberately a hybrid of strengths, not a blend of five skins:

- **Atlas** supplies the layout, palette, graph-first home and network workspace.
- **Lumen** supplies spacing discipline, component states and the safest motion rules.
- **Reading Room** supplies the serif display face for paper titles and section heads.

**Choose a different primary if:**

- You want the safest mainstream first impression: **Lumen**.
- Your first users are humanities or long-form readers: **Reading Room**.
- You want maximum density and the lowest build effort: **Swiss Index**.
- You want the strongest dark demo and graph atmosphere: **Aurora**.

Pick one primary and at most two borrowed traits. Blending all five would produce an interface with no point of view.

### At a glance

| Direction | Thesis | Trust | Density | Distinctiveness | Graph-first | Build effort | Best for | Main risk |
|---|---|---|---|---|---|---|---|---|
| **Reading Room** | Warm editorial calm | High | Medium | High | Low | Medium | Humanities, long-form reading, archives | Can read as legacy if spacing loosens |
| **Lumen** | Precise, airy, contemporary | High | Medium | Medium | Medium | Medium | Broad researcher audience, demo-first launch | Blue can feel generic without editorial detail |
| **Atlas** | Scholarly cartography | High | High | High | High | High | Literature reviews, power users, differentiated launch | Graph onboarding and build cost |
| **Swiss Index** | Modernist signal, no noise | High | High | High | Low | Low | Journal tables, maximum density | Colder first impression |
| **Aurora** | Nocturnal, luminous, spatial | Medium | Medium | High | High | High | Graph exploration, evening work, dark demo | Dark-first reduces long-read comfort |

---

## 3. The five directions

Each palette table lists the roles that carry meaning. The full token set, including `surface2`, `surface3`, soft semantic backgrounds and graph colours 4–6, is in [`themes.css`](themes.css) and can be copied from the lab.

`Link text` is the value used for links and text actions. It equals the brand colour except where the brand fill is too light for body-size link text; Lumen light uses a darker `brandText` (`#2457D6`).

### 01 · Reading Room

**Thesis:** A quiet, paper-first workspace that makes long reading and careful citation feel natural.

**Palette**

| Role | Light | Dark |
|---|---|---|
| Canvas | `#F6F1E7` | `#141816` |
| Surface | `#FFFCF5` | `#1B211E` |
| Ink | `#1E2328` | `#EDE7DA` |
| Muted | `#5C625F` | `#A9B0A8` |
| Brand fill | `#1F5A52` | `#79C2B2` |
| Link text | `#1F5A52` | `#79C2B2` |
| Accent | `#9A4E2F` | `#D9926B` |
| Header | `#1C2A26` | `#0F1412` |
| Graph 1 · cites | `#1F5A52` | `#79C2B2` |
| Graph 2 · cited by | `#9A4E2F` | `#D9926B` |
| Graph 3 · shared method | `#9A7A45` | `#D6B87A` |

**Type:** Georgia / Iowan Old Style / Palatino for titles and section heads; Segoe UI Variable for metadata, controls and body. Radius 12 / 8 / 18 px. Display tracking −0.014 em.

**Motion:** 160–240 ms, ease-out. Page and card fades, a short underline draw on active navigation. No bounce, no parallax.

**Network:** An ink-on-paper constellation. Thin sepia edges, small circular nodes, serif labels. It should feel like a map drawn in the margin of a book, not a dashboard widget.

**Strengths:** Best reading rhythm of the five; distinctive without being loud; immediately credible for humanities users.

**Watch-outs:** Can read as legacy if spacing is loose; warm palettes need precise neutral steps so metadata does not turn muddy.

**Best for:** Humanities, long-form reading, thesis and archive work.

---

### 02 · Lumen

**Thesis:** A clear, fast, high-trust workspace with Apple-like restraint and a calm blue signal.

**Palette**

| Role | Light | Dark |
|---|---|---|
| Canvas | `#F4F6F9` | `#0B0D10` |
| Surface | `#FFFFFF` | `#16191E` |
| Ink | `#171A1F` | `#F2F4F7` |
| Muted | `#5B6472` | `#A5AEBB` |
| Brand fill | `#2E6BFF` | `#6E9BFF` |
| Link text | `#2457D6` | `#6E9BFF` |
| Accent | `#0E9F8A` | `#4FD1C5` |
| Header | `#FFFFFF` | `#101318` |
| Graph 1 · cites | `#2E6BFF` | `#6E9BFF` |
| Graph 2 · cited by | `#0E9F8A` | `#4FD1C5` |
| Graph 3 · shared method | `#B86B00` | `#F0C15C` |

**Type:** Segoe UI Variable Display for headlines; Segoe UI Variable Text for body and metadata. Radius 18 / 10 / 24 px. Tight display tracking (−0.026 em) and tabular numerals for dense scholarly data.

**Motion:** 140–320 ms, spring-like ease-out. Route changes use the View Transitions API where supported; focus rings and card lifts are short and reversible. The lab now uses a deterministic CSS entry animation so a deferred browser transition can never leave the view state out of sync.

**Network:** Bright nodes on a faint grid, soft halos and curved edges. The graph stays legible in both themes and always has a list equivalent.

**Strengths:** Safest mainstream first impression; excellent at 360 px and 1440 px; motion system is easy to explain and test.

**Watch-outs:** Blue can feel generic without editorial details; needs a distinctive graph treatment to avoid SaaS sameness.

**Best for:** Broad researcher audience, demo-first launch, mainstream SaaS polish.

---

### 03 · Atlas — recommended

**Thesis:** A map-first research environment where the citation graph is a primary way to navigate a field.

**Palette**

| Role | Light | Dark |
|---|---|---|
| Canvas | `#F3EBDD` | `#0D1520` |
| Surface | `#FBF6EC` | `#131E2B` |
| Ink | `#16202C` | `#EDE4D3` |
| Muted | `#59625B` | `#A8B1AE` |
| Brand fill | `#173A5E` | `#7FB3D5` |
| Link text | `#173A5E` | `#7FB3D5` |
| Accent | `#B5653A` | `#E09A6A` |
| Header | `#0D1B2A` | `#08111B` |
| Graph 1 · cites | `#173A5E` | `#7FB3D5` |
| Graph 2 · cited by | `#B5653A` | `#E09A6A` |
| Graph 3 · shared method | `#6E8B6B` | `#9BC49A` |

**Type:** Georgia for paper titles and section heads; Segoe UI Variable for metadata, filters and controls. Radius 10 / 7 / 16 px. Display tracking −0.012 em.

**Motion:** 160–320 ms, ease-out. The map settles into place after a query, then stays still. Focus-plus-context dims unrelated nodes instead of moving everything.

**Network:** The hero surface. Typed edges, cluster labels, a mini-map and a synchronized list. Node size encodes degree within the current view, never a fabricated citation count.

**Strengths:** Strongest product differentiation; supports real literature-review work; scales from a home card to a full network workspace.

**Watch-outs:** Graph complexity needs onboarding; highest build effort of the five. The first-run graph must show a useful one-hop view, not an empty canvas.

**Best for:** Literature reviews, power users, a differentiated launch.

**Signature moves:** Graph-first home · typed edges + list parity · copper action accent.

---

### 04 · Swiss Index

**Thesis:** A precise, high-density index for researchers who want signal, not decoration.

**Palette**

| Role | Light | Dark |
|---|---|---|
| Canvas | `#F7F7F2` | `#0E0E0C` |
| Surface | `#FFFFFF` | `#161614` |
| Ink | `#111111` | `#F4F4EE` |
| Muted | `#5A5A55` | `#A8A8A0` |
| Brand fill | `#1B2ACC` | `#7C8CFF` |
| Link text | `#1B2ACC` | `#7C8CFF` |
| Accent | `#E03C31` | `#FF6B5E` |
| Header | `#111111` | `#0A0A08` |
| Graph 1 · cites | `#1B2ACC` | `#7C8CFF` |
| Graph 2 · cited by | `#E03C31` | `#FF6B5E` |
| Graph 3 · shared method | `#A67C00` | `#F2C300` |

**Type:** Arial / Helvetica-style grotesque for headlines; Segoe UI Variable for body. Radius 2 px. Display tracking −0.035 em. Uppercase eyebrows and oversized numerals create hierarchy without decoration.

**Motion:** 90–180 ms, near-linear. Snappy state changes, no bounce, no ambient motion. The interface should feel like a well-made tool.

**Network:** Geometric nodes, straight edges, monochrome context and one signal colour. The graph is precise and analytical; the list is always visible.

**Strengths:** Excellent for tables and journal lists; lowest build effort; strong editorial confidence.

**Watch-outs:** Colder first impression; density must collapse carefully at 360 px.

**Best for:** Power users, journal tables, maximum information density.

---

### 05 · Aurora

**Thesis:** A dark-first, spatial workspace where the network glows and reading feels focused.

**Palette**

| Role | Light | Dark |
|---|---|---|
| Canvas | `#F5F6FA` | `#090B12` |
| Surface | `#FFFFFF` | `#10141F` |
| Ink | `#171A22` | `#E9ECF5` |
| Muted | `#5B6478` | `#9AA3B8` |
| Brand fill | `#3B5BDB` | `#7C9CFF` |
| Link text | `#3B5BDB` | `#7C9CFF` |
| Accent | `#0E9F8A` | `#4FE0C1` |
| Header | `#FFFFFF` | `#0B0F1A` |
| Graph 1 · cites | `#3B5BDB` | `#7C9CFF` |
| Graph 2 · cited by | `#0E9F8A` | `#4FE0C1` |
| Graph 3 · shared method | `#7A5AF8` | `#C4A7FF` |

**Type:** Segoe UI Variable Display with light weights for headlines; Segoe UI Variable Text for body. Radius 20 / 12 / 28 px. Display tracking −0.024 em. Generous line height keeps the dark theme calm.

**Motion:** 160–380 ms, soft ease-out. Depth transitions and node fades, but no parallax and no constant movement. Reduced motion removes the glow animation entirely.

**Network:** Luminous nodes on a deep field, gradient edges and dimmed context. The graph is the hero, but the list stays equal and accessible.

**Strengths:** Strong dark demo; graph exploration feels alive; premium visual memory.

**Watch-outs:** Dark-first can reduce long-read comfort; gradients must stay subtle to avoid trend fatigue. The light theme must remain a designed "dawn" counterpart, not an inversion.

**Best for:** Graph exploration, evening work, a premium dark demo.

---

## 4. Shared system rules

These rules apply to every direction and should survive implementation.

### Colour roles

- **Canvas** is the page. **Surface** is a panel or card. **Surface 2** is an inset, table header or quiet strip.
- **Ink** is primary text. **Muted** is metadata and secondary copy, never the only carrier of critical meaning.
- **Brand fill** is for solid buttons and the active navigation mark. **Link text** is for links and text actions. Do not use the brand fill for small text unless it passes 4.5:1.
- **Accent** is for action and relationship emphasis, not decoration. In Atlas and Reading Room it is copper/oxblood; in Lumen and Aurora it is teal.
- **OK / warning / danger** keep their own soft backgrounds. Status is always also expressed in text, never colour alone.
- **Graph colours** are reserved for relationships and clusters. They are not decorative accents for cards or buttons.
- `lineStrong` exists because the decorative hairline (`line`) is intentionally quieter. Interactive boundaries and graph marks use `lineStrong` and meet the 3:1 UI target.

### Type

- Display and body are separate roles. Serif titles carry the scholarly voice in Reading Room and Atlas; sans titles carry precision in Lumen, Swiss and Aurora.
- No external fonts. The stacks degrade to Georgia or Segoe UI on Windows and to system serif/sans elsewhere.
- Metadata is small but never below 9 px in the preview; the live app should keep body text at 14–16 px and metadata at 12 px or larger where possible.
- Numerals should use tabular figures in tables and metadata once the live app adopts them.

### Shape and state

- Each direction owns its radius scale. Do not mix a 2 px Swiss control with a 24 px Lumen card.
- Hover and active states change background, border or underline. They do not move content more than 1–2 px.
- Focus is a 3 px ring with a 2 px offset. It is never removed.
- Selected tabs use `aria-selected`; pressed toggles use `aria-pressed`; the current preview nav item uses `aria-current="page"`.
- Disabled states are planned for the live app; the lab does not fake disabled controls.

### Motion

- Animate opacity and transform only. Avoid animating layout, width or height during interaction.
- Durations: Swiss 90–180 ms; Lumen 140–320 ms; Reading Room 160–240 ms; Atlas 160–320 ms; Aurora 160–380 ms.
- No bounce, parallax, autoplay carousels or ambient movement.
- `prefers-reduced-motion: reduce` removes entry animations, node fades and replay. State changes remain instant and complete.
- A deferred animation must never own state. The lab applies view changes synchronously and treats the animation as decoration; the live app should do the same.

### Data honesty

- Demo records are labelled **Sample record**, **Sample authors** and **Sample Journal**.
- Missing metrics are labelled **Metrics not shown · data unavailable**, never zero.
- Graph edges are labelled by relationship type. A partial graph says it is partial.
- Source and retrieval date belong on every record detail. The preview shows the source stamp; the live app must show the date.
- No fake notifications, badge counts, messages, citations or download numbers.

---

## 5. Network view specification

The network is the differentiator, so it needs a specification rather than a decorative SVG.

### Structure

- **Seed paper at the centre.** The default view is one hop: papers the seed cites, papers that cite it, and papers sharing a method or topic where the data supports that relation.
- **Typed edges.** Solid = cites the seed; dashed = cited by the seed; dotted = shared method. The legend names every type. Line style and colour both carry the distinction.
- **Node size = degree within the current view.** Never use a citation count to size a node. If the data is incomplete, the graph says so.
- **Cluster labels** are short and human-readable. They describe the relation or field, not a fabricated topic model.
- **A synchronized list** repeats every node with its relation badge, title, source and a link to the record. The graph is never the only way to reach a paper.
- **Detail panel** (live app) shows title, authors, year, source, DOI/link and retrieval date. It does not show metrics unless a real source provided them.

### Interaction

- **Focus + context.** Selecting a node dims unrelated nodes and edges; it does not re-layout the whole graph. A clear "Back to overview" action restores the full view.
- **Expand one hop** is explicit. The graph does not silently grow until it becomes unreadable.
- **Keyboard.** The list is the keyboard path. Arrow keys move through connected papers; Enter opens the record; Escape returns to the overview.
- **Hover is optional.** Every hover affordance has a focus and list equivalent.
- **Mobile.** Below 600 px the graph stays compact and the list becomes single-column; the list is always complete. On very small screens the graph can collapse to a simplified one-hop map or sit behind "Show map" without hiding any record.
- **Reduced motion.** No node fade, glow or animated edge draw. Selection changes are instant.

### Honesty and limits

- Only use citation links that OpenAlex or Crossref actually return. Do not infer a citation from shared keywords.
- If only part of the neighbourhood is available, show **Partial graph · N known connections** and do not imply completeness.
- Do not scrape Google Scholar or ResearchGate. The graph is built from open metadata and stored links only.
- The graph stores metadata and links, not full text. Uploaded manuscripts never leave the machine.
- If the graph is empty, show an honest empty state with the reason (no DOI, no open citation data, source unavailable) and a link to the record's source.

---

## 6. Accessibility and verification

### Contrast audit

Every direction/theme block was checked with a script that computes WCAG relative luminance. Each block passes 25 checks: body text at 4.5:1, UI boundaries and graph marks at 3:1, header text, soft backgrounds and focus rings.

| Direction | Theme | Link text on surface | Muted on surface 2 |
|---|---|---:|---:|
| Reading Room | Light | 7.76:1 | 5.08:1 |
| Reading Room | Dark | 7.93:1 | 6.53:1 |
| Lumen | Light | 6.16:1 | 5.13:1 |
| Lumen | Dark | 6.54:1 | 6.97:1 |
| Atlas | Light | 10.81:1 | 4.67:1 |
| Atlas | Dark | 7.46:1 | 6.73:1 |
| Swiss Index | Light | 9.33:1 | 5.84:1 |
| Swiss Index | Dark | 6.08:1 | 6.90:1 |
| Aurora | Light | 5.67:1 | 5.11:1 |
| Aurora | Dark | 7.06:1 | 6.66:1 |

This is an automated contrast audit, not a full WCAG conformance claim. Manual review is still required for reading order, focus order, zoom, screen-reader output and cognitive load. The lab includes a skip link, visible focus rings, labelled SVG graphics, list parity for the graph, keyboard arrow keys on the preview tabs and reduced-motion handling.

### Responsive verification

The lab and the simulated app were measured at 360, 768, 1024 and 1440 CSS pixels.

| Viewport | App frame | Page overflow | App overflow | Header rows | Direction rail |
|---|---:|---:|---:|---|---|
| 360 × 800 | 313 px | 0 | 0 | 2 | Horizontal, active card centred |
| 768 × 1000 | 721 px | 0 | 0 | 2 | Horizontal, scrollable |
| 1024 × 900 | 953 px | 0 | 0 | 1 | Five-column grid |
| 1440 × 1000 | 1075 px | 0 | 0 | 1 | Vertical sticky rail |

The app header keeps brand and actions on the first row and moves navigation to a second row below 840 px of container width. The network view stacks the graph above the list below 840 px and uses a single-column list below 600 px. The 360 px direction rail centres the active card and masks the edges; partial adjacent cards are intentional.

### Keyboard and semantics

- Preview tabs support Left/Right/Home/End and expose `aria-selected` plus `tabindex`.
- The skip link targets the design-direction heading, bypassing the lab header and direction rail.
- The direction cards and theme/width toggles expose `aria-pressed`.
- The graph has a `<title>` and `<desc>`; the connected-paper list is the accessible equivalent.
- Relationship badges use text plus a border colour, not colour alone.
- The toast is a polite live region; the lab status is a separate polite live region.
- The phone preview scrolls inside its frame without trapping keyboard focus.

### What the lab does not prove

The concept lab is not a production build. It does not prove:

- real OpenAlex/Crossref payload density or latency;
- very long author lists, missing years, retractions or duplicate records;
- loading, error, empty, offline and rate-limited states;
- graph performance with hundreds of nodes;
- screen-reader output on every browser;
- the final app's form validation, authentication or invite flow.

Those belong in the implementation and Phase 6 test plan.

---

## 7. Implementation plan after sign-off

1. **Lock the direction and tokens.** Choose a primary and at most two borrowed traits. Freeze the token names and values in a short addendum to this document.
2. **Map tokens into the live stylesheet.** Replace the current `:root` and `[data-theme="dark"]` blocks in `research_hub/static/style.css` with the chosen system. Add semantic tokens that the current CSS lacks: `lineStrong`, `brandText`, `headerBg`, `headerInk`, `headerMuted`, `headerLine`, `graph1`–`graph6`.
3. **Restyle the existing shell first.** Header, navigation, search, paper cards, forms, tables, empty states and settings. Keep the current DOM and routes where possible; do not rewrite working behaviour for a visual change.
4. **Add the network workspace.** Use only citation fields already available from OpenAlex/Crossref. Add the list-equivalent view first, then the SVG graph. Handle partial and empty data explicitly.
5. **Audit and test.** Re-run the contrast script, keyboard pass and 360/768/1024/1440 measurements. Run the 115-test suite after every integration commit. Add tests for any new endpoint or data transformation.
6. **Keep the beta honest.** No fake counts, messages or metrics. ORCID stays labelled beta and consent-based. The ORCID public API's non-commercial terms still need review, licensing or removal before any revenue-generating launch.
7. **Only then start Phase 6.** The direction is chosen and the Atlas tokens and
   network workspace are integrated (v0.9.4), so Phase 6 is next.

**Effort guide:** Swiss Index is the lowest-effort restyle; Lumen and Reading Room are medium; Atlas and Aurora are high because the graph workspace and its states are part of the product, not a skin.

---

## 8. Decision

**Decision (2026-11-28): Atlas primary, Reading Room serif titles, Lumen
spacing and motion discipline, light-first, citation network as a first-class
Literature workspace.**

The supplied **Literature network** reference image is the sign-off. It shows
Atlas light with the network workspace active, so the live implementation
starts there rather than restyling every surface first.

**Primary**

- [x] **Atlas** — selected: graph-first, scholarly, differentiated.
- [ ] **Lumen** — safest mainstream, airy and precise.
- [ ] **Reading Room** — warm editorial, best for humanities.
- [ ] **Swiss Index** — dense, fast, lowest build effort.
- [ ] **Aurora** — dark-first, luminous, premium demo.

**Borrow**

- [x] Lumen spacing and motion discipline
- [x] Reading Room serif titles
- [x] Atlas graph workspace
- [ ] Swiss density and table rules
- [ ] Aurora dark treatment
- [ ] None — keep the chosen direction pure

**Two product questions**

- [x] **Graph-first Literature workspace.** The citation network is a primary
  way to navigate a field, with a list equivalent and honest partial states.
  Research Home keeps its feed-first layout for the beta and links into the
  network; a graph-first home is a post-beta experiment, not a claim about the
  current build.
- [x] **Light-first with a designed dark theme.** Atlas light is the default;
  the dark tokens remain a complete counterpart, not an inversion.

### Decision record

| Item | Value |
|---|---|
| Primary direction | Atlas |
| Borrowed traits | Lumen spacing/motion; Reading Room serif titles |
| Theme order | Light first, dark designed |
| Network posture | Graph-first workspace with list parity |
| First live slice | Atlas tokens + Citation Network tab in Literature & Integrity |
| Evidence | Supplied Literature-network reference image; lab verified at 360/768/1024/1440 px; 25 contrast checks per theme |
| Deferred | Graph-first home experiment; shared-method edges; publisher-perfect formatting |

The implementation sequence remains: tokens → shell restyle → network workspace
→ audit → Phase 6. The live app must not claim a graph-first home or a complete
citation graph until those are actually built.

---

## 9. Files

| File | Role |
|---|---|
| [`ui-lab.html`](ui-lab.html) | Lab structure, preview markup, compare cards and recommendation. |
| [`lab.css`](lab.css) | Lab chrome, controls, responsive layout and comparison sections. |
| [`themes.css`](themes.css) | All five light/dark token systems and direction-specific type/shape. |
| [`preview.css`](preview.css) | Simulated Research Hub app, network graph, container queries and motion. |
| [`lab.js`](lab.js) | Direction/theme/viewport/view switching, palette rendering, copy, toasts and keyboard support. |
| `research_hub/static/style.css` | Live Atlas tokens and network workspace styles (v0.9.4). |
| `PROJECT_STATUS.md` | Phase tracker and next-phase status. |
| `CHANGELOG.md` | Release history through v0.9.4. |

The temporary `_viewport_check.html` harness was used only for the 360/768/1024/1440 measurements and has been removed after verification.

---

## Appendix · Research basis

These are working principles drawn from the concept review, not claims about any specific competitor.

1. **Reading first.** Scholarly interfaces earn trust by protecting the reading column. Chrome recedes, paper titles get an authored voice, and metadata stays quiet but complete.
2. **Provenance over polish.** Source, retrieval date and honest missing-data states matter more than dashboards. A beautiful interface that invents a metric is worse than a plain one that does not.
3. **Graph plus list parity.** Citation tools fail when the graph is the only path to a paper. Every node needs a list equivalent, every edge needs a named relationship, and partial data must say it is partial.
4. **Calm motion.** Short opacity/transform transitions explain arrival; ambient movement, bounce and parallax do not. Reduced motion is a first-class mode, not an afterthought.
5. **Colour as a role.** One navigation signal, one action accent, one reserved graph palette. Body text at 4.5:1 and UI marks at 3:1 are the floor, not the goal.
6. **Density with air.** High information density works when spacing, rules and type hierarchy are strict. Mobile should collapse density, not shrink text into illegibility.
7. **Distinctiveness without novelty.** The product difference is the network workspace and the honesty of the record, not a decorative gradient or a trendy glass panel.
