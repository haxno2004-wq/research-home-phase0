# Homepage Wireframe — Research Home / For You

**Phase:** 0
**Direction:** The Reading Room
**Viewports:** 1440, 1024, 768, 360
**Status:** proposal; no implementation yet

Legend: `[Real]` = route/action exists today · `[Rename]` = real surface, proposed label · `[Soon]` = disabled future item · `[Phase 3]` = visible but unavailable until the project model ships.

---

## 1. Structural grid

### ≥1280 px

```
┌─────────────────────┬──────────────────────────────────────────────────────────────┐
│ LEFT RAIL 248 px    │ UTILITY BAR 56 px                                            │
│ (full height)       │ breadcrumb · search · add paper · profile                    │
│                     ├──────────────────────────────────────────────────────────────┤
│ wordmark            │ PAGE HEAD (spans feed + context)                             │
│                     │ RESEARCH HOME                          Refresh  Personalise   │
│ WORKSPACE           │ For You                                                      │
│ nav items           │ Recent work matched to your research terms and the           │
│                     │ researchers you follow.                                      │
│ COMING NEXT         │ ───────────────────────────────────────────────────────────  │
│ disabled items      │ Based on “term one”, “term two” · 4 researchers · Edit       │
│                     │                                                              │
│                     │ ┌─ FEED 1fr (640-780 px) ───────────┐ ┌─ CONTEXT 300 px ───┐ │
│                     │ │ All  Following  OA  Reviews       │ │ YOUR TERMS     Edit│ │
│                     │ │ 20 recent works      [Filter...]  │ │ “term one”      →  │ │
│                     │ │ ───────────────────────────────── │ │ “term two”      →  │ │
│                     │ │ FOLLOWING · why                   │ │ ────────────────── │ │
│                     │ │ Title                             │ │ RESEARCHERS        │ │
│                     │ │ Authors                           │ │ A. Rao    [Follow] │ │
│                     │ │ Journal · 2026 · OPEN ACCESS      │ │ B. Chen   [Follow] │ │
│                     │ │ Abstract ▸                        │ │ ────────────────── │ │
│                     │ │ Open  Cite  Save     ⋯ Add [P3]   │ │ DEADLINES (if any) │ │
│                     │ │ OpenAlex · DOI · retrieved        │ │ ────────────────── │ │
│                     │ │ ───────────────────────────────── │ │ ABOUT THIS FEED    │ │
│                     │ │ … more rows …                     │ │ OpenAlex · 6 h     │ │
│                     │ │ [Load more] [Phase 3]             │ └────────────────────┘ │
│                     │ └───────────────────────────────────┘                        │
│ Settings            │                                                              │
│ Invite-only beta    │                                                              │
└─────────────────────┴──────────────────────────────────────────────────────────────┘
```

- The rail owns product identity. The utility bar does not repeat the wordmark.
- Page head spans the feed and context columns; the context rail starts at the filter row.
- The feed column is capped so a title rarely exceeds 3 lines at 22 px.
- The context rail is sticky from the filter row to the viewport bottom.

### 1024-1179 px — context becomes a strip

```
┌──────────────────┬────────────────────────────────────────────────────────────┐
│ LEFT RAIL 220 px │ UTILITY BAR 56 px                                          │
│                  ├────────────────────────────────────────────────────────────┤
│ …                │ RESEARCH HOME                         Refresh  Personalise  │
│                  │ For You                                                    │
│                  │ Recent work matched to your terms and followed researchers.│
│                  │ ──────────────────────────────────────────────────────────  │
│                  │ CONTEXT FOR YOU (horizontal, 2 modules)                    │
│                  │ Terms: “term one” · “term two”   |   Researchers: 2 [Follow]│
│                  │ ──────────────────────────────────────────────────────────  │
│                  │ All  Following  OA  Reviews        [Filter this feed]       │
│                  │ 20 recent works                                             │
│                  │ ──────────────────────────────────────────────────────────  │
│                  │ FOLLOWING · why                                             │
│                  │ Title                                                       │
│                  │ Authors                                                     │
│                  │ Journal · 2026 · OPEN ACCESS                                │
│                  │ Abstract ▸                                                  │
│                  │ Open  Cite  Save                    ⋯ Add to project [P3]   │
│                  │ OpenAlex · DOI · retrieved                                  │
│                  │ …                                                           │
└──────────────────┴────────────────────────────────────────────────────────────┘
```

The strip keeps the two highest-value modules visible without stealing a full column. “More context” opens a disclosure with deadlines/about.

---

## 2. Desktop 1440 px — annotated

```
┌──────────────────────┬───────────────────────────────────────────────────────────────────────┐
│ Research Platform    │ Research Home / For You            [Search literature…]  [+]  (R)    │ 56
│                      ├───────────────────────────────────────────────────────────────────────┤
│ WORKSPACE            │ RESEARCH HOME                                    Refresh  Personalise  │
│ ▪ Research Home      │ For You                                                               │
│   Discover           │ Recent work matched to your research terms and the researchers you    │
│   My Library         │ follow.                                                               │
│   Papers             │ ───────────────────────────────────────────────────────────────────   │
│   Documents          │ Based on: “term one”, “term two” · 4 researchers followed · Edit      │
│   Journal Finder     │                                                                       │
│   Literature         │ ┌─ FEED ───────────────────────────────────┐ ┌─ CONTEXT ───────────┐ │
│   Portfolio          │ │ All  Following  Open access  Reviews     │ │ YOUR TERMS     Edit │ │
│                      │ │ 20 recent works          [Filter feed…]  │ │ “term one”      →   │ │
│ COMING NEXT          │ │ ──────────────────────────────────────── │ │ “term two”      →   │ │
│   My Projects  Soon  │ │ FOLLOWING · because you follow A. Rao    │ │ ─────────────────── │ │
│   Collaborations     │ │ A Reliable Method for …                  │ │ RESEARCHERS         │ │
│   Manuscript Studio  │ │ A. Rao, B. Chen, et al.   Following      │ │ A. Rao   [Follow]   │ │
│   Research Intel.    │ │ Journal of … · 2026 · OPEN ACCESS        │ │ B. Chen  [Follow]   │ │
│   Publishing         │ │ Abstract ▸                               │ │ ─────────────────── │ │
│                      │ │ [Open] [Cite] [Save]    [⋯ Add to project]│ │ DEADLINES (if any)  │ │
│ ───────────────────  │ │ OpenAlex · DOI 10.xxxx/xxxx · retrieved  │ │ ─────────────────── │ │
│ Settings             │ │ ──────────────────────────────────────── │ │ ABOUT THIS FEED     │ │
│ Invite-only beta     │ │ TOPIC MATCH · 2 of your terms            │ │ OpenAlex (CC0)      │ │
│                      │ │ …                                        │ │ 6 h cache · 15 min  │ │
│                      │ │ ──────────────────────────────────────── │ │ Coverage varies     │ │
│                      │ │ … 18 more rows …                         │ └─────────────────────┘ │
│                      │ │ [Load more]  [Phase 3]                   │                         │
│                      │ └──────────────────────────────────────────┘                         │
└──────────────────────┴───────────────────────────────────────────────────────────────────────┘
```

Annotations:

1. **Rail** — `[Real]` items only. `Soon` items are disabled text, not links; `aria-disabled="true"`; visible reason on focus/hover.
2. **Utility bar** — search is a real global search; `+` is add paper; `(R)` is the profile menu. No notification bell until notifications are real.
3. **Page head** — `For You` is the page identity. “Personalise” goes to real interest settings (saved papers / library terms).
4. **Interest line** — only real `queries`; no invented topics.
5. **Filter tabs** — `All`, `Following`, `Open access`, `Reviews` all operate on the loaded set. If a filter would produce an empty set, show the empty state.
6. **Feed row** — see anatomy below.
7. **Context** — no KPI strip. Modules disappear when empty; “About this feed” always present.
8. **Load more** — only after the API supports paging. Until then, show “20 recent works” and no control.

---

## 3. Publication row anatomy

```
FOLLOWING · because you follow A. Rao                     ← 11 px small caps, muted/teal
A Reliable Method for Source-Linked Literature Review      ← 22 px display serif, 600, max 3 lines
A. Rao, B. Chen, D. Okafor, et al.   Following            ← 13.5 px sans, ink-2, followed marker
Journal of Research Practice · 2026 · OPEN ACCESS         ← 12.5 px muted; OA text token
Abstract ▸                                                 ← 13.5 px sans, disclosure
Open   Cite   Save                          ⋯ Add to project [Phase 3]
OpenAlex · DOI 10.5555/example · retrieved 9 Dec 2026      ← 11.5 px muted; DOI mono
────────────────────────────────────────────────────────── ← 1 px rule
```

Rules:

- No card, no radius, no shadow.
- The title is the link; `Open` is an explicit secondary action for users who do not infer that.
- `Cite` opens the citation modal; `Save` toggles state; `Add to project` is disabled with a “Phase 3” reason until projects exist.
- Open access and following are text, not coloured pills.
- Citation count is not in the row; if shown, it belongs in the provenance line or an “About this work” disclosure.
- Abstract is a real `<details>` element, not a tooltip.

---

## 4. Tablet 768 px

```
┌──────────────────────────────────────────────────────────────┐
│ ☰   Research Platform        [Search]   [+]   (R)           │ 56
├──────────────────────────────────────────────────────────────┤
│ RESEARCH HOME                                                │
│ For You                                                      │
│ Recent work matched to your research terms and the            │
│ researchers you follow.                                      │
│ ──────────────────────────────────────────────────────────── │
│ Context for you ▸                              (collapsed)   │
│ ──────────────────────────────────────────────────────────── │
│ All   Following   OA   Reviews          [Filter]             │
│ 20 recent works                                              │
│ ──────────────────────────────────────────────────────────── │
│ FOLLOWING · because you follow A. Rao                        │
│ A Reliable Method for Source-Linked Literature Review        │
│ A. Rao, B. Chen, et al.   Following                          │
│ Journal of Research Practice · 2026 · OPEN ACCESS            │
│ Abstract ▸                                                   │
│ [Open]  [Cite]  [Save]                  [⋯]                  │
│ OpenAlex · DOI · retrieved 9 Dec 2026                        │
│ ──────────────────────────────────────────────────────────── │
│ TOPIC MATCH · 2 of your terms                                │
│ …                                                            │
└──────────────────────────────────────────────────────────────┘
```

- The rail is a drawer, opened by `☰`; it overlays the page from the left, full height, with a scrim.
- The context rail becomes a disclosure above the feed; it remembers open/closed state per session.
- Feed actions stay on one line; the overflow menu holds `Add to project` (disabled).
- The page head actions move below the deck if they do not fit beside the title.

### Nav drawer (768 and 360)

```
┌──────────────────────────────┐
│ Research Platform       ×    │
│                              │
│ WORKSPACE                    │
│ ▪ Research Home              │
│   Discover                   │
│   My Library                 │
│   Papers                     │
│   Documents                  │
│   Journal Finder             │
│   Literature                 │
│   Portfolio                  │
│                              │
│ COMING NEXT                  │
│   My Projects          Soon  │
│   Collaborations       Soon  │
│   Manuscript Studio    Soon  │
│   Research Intelligence Soon │
│   Publishing           Soon  │
│                              │
│ ───────────────────────────  │
│ Settings                     │
│ Invite-only beta             │
└──────────────────────────────┘
```

- Full-height panel, 280-320 px wide, `--rail-bg`; scrim `rgba(14,41,47,.45)`.
- Focus is trapped while open; `Esc` closes; focus returns to `☰`.
- `Soon` items are not focusable as links; if they must be discoverable, use a disabled button with `aria-disabled` and a description.

---

## 5. Mobile 360 px

```
┌──────────────────────────────────────┐
│ ☰   Research            [🔍]   [+]  │ 52
├──────────────────────────────────────┤
│ RESEARCH HOME                        │
│ For You                              │
│ Recent work matched to your research │
│ terms and the researchers you follow.│
│ ──────────────────────────────────── │
│ Context ▸                            │
│ All  Following  OA  Rev…   (scroll)  │
│ 20 recent works                      │
│ ──────────────────────────────────── │
│ FOLLOWING · why                      │
│ A Reliable Method for Source-Linked  │
│ Literature Review                    │
│ A. Rao, B. Chen, et al.              │
│ Following                            │
│ Journal of Research Practice · 2026  │
│ OPEN ACCESS                          │
│ Abstract ▸                           │
│ [Open]  [Cite]  [Save]               │
│ [⋯ More]                             │
│ OpenAlex · DOI · retrieved 9 Dec     │
│ ──────────────────────────────────── │
│ TOPIC MATCH · 2 of your terms        │
│ …                                    │
└──────────────────────────────────────┘
```

- Page padding 16 px; title 30-32 px; feed title 19 px, 1.28 line-height.
- Filter tabs scroll horizontally with a fade edge; no wrapping into two rows.
- Feed actions: primary three on one row; `More` opens a sheet with `Add to project` (disabled) and “Copy DOI”.
- Context opens a bottom sheet with the same modules; no content is hidden permanently.
- Author line and provenance wrap; DOI uses `overflow-wrap:anywhere`.
- All primary touch targets ≥44 px; secondary ≥24 px.

---

## 6. State wireframes

### Loading

```
┌─ FEED ─────────────────────────────────────┐
│ All  Following  Open access  Reviews        │
│ Loading research feed…                     │
│ ─────────────────────────────────────────  │
│ ████████████  (11 px)                      │
│ ███████████████████████████  (22 px)       │
│ ██████████████  (13.5 px)                  │
│ ███████████████████████  (12.5 px)         │
│ ██████████  (11.5 px)                      │
│ ─────────────────────────────────────────  │
│ ████████████                               │
│ ██████████████████████                     │
│ …                                          │
└────────────────────────────────────────────┘
```

Static `--wash` blocks; no shimmer; `aria-busy="true"`; a visually hidden live message.

### Empty

```
┌─ FEED ─────────────────────────────────────┐
│ No recent works to show                    │
│ The provider returned no articles or       │
│ reviews for this window. Nothing has been  │
│ simulated.                                 │
│ [Search literature]                        │
└────────────────────────────────────────────┘
```

Serif heading 26 px; one sentence 15 px; one action. No card.

### Error (with cache)

```
┌─ FEED ─────────────────────────────────────┐
│ ║ Live data could not be loaded. Showing    │
│ ║ the last cached results from 08:14.       │
│ ║ OpenAlex: rate limit reached.   [Retry]   │
│ ─────────────────────────────────────────  │
│ … cached rows …                            │
└────────────────────────────────────────────┘
```

3 px `--bad` left border; `--bad-soft`; text not colour-only.

### Cite modal

```
┌────────────────────────────────────────────┐
│ Cite this work                         ×   │
│                                            │
│ Rao, A., Chen, B., & Okafor, D. (2026).    │
│ A reliable method for source-linked …      │
│ Journal of Research Practice, 12(3), 44-61.│
│ https://doi.org/10.5555/example            │
│                                            │
│ Generated from OpenAlex metadata. Verify   │
│ authors, venue and year before use.        │
│                                            │
│ [Copy citation]                  [Close]   │
└────────────────────────────────────────────┘
```

The example above is a **layout sample**, not real research data. Implementation must generate from actual metadata and never invent missing fields.

---

## 7. Navigation inventory

| Label | Destination | Status | Note |
|---|---|---|---|
| Research Home | `#/home` | **Real** | Existing |
| Discover | `#/literature/discover` | **Real** | Existing subroute |
| My Library | `#/literature/library` | **Real** | Existing subroute |
| Papers & submissions | `#/papers` | **Real** | Proposed label “Publishing” needs owner approval |
| Documents | `#/documents` | **Real** | Not the same as “Manuscript Studio” |
| Journal Finder | `#/journals` | **Real** | Existing |
| Literature & integrity | `#/literature` | **Real** | Proposed “Research Intelligence” needs scope approval |
| Portfolio | `#/portfolio` | **Real** | Proposed “Research Profile” needs owner approval |
| Settings | `#/settings` | **Real** | Move into rail foot |
| My Projects | — | **Soon** | No route/model yet |
| Collaborations | — | **Soon** | No route/model yet |
| Manuscript Studio | — | **Soon** | Documents exists, but a studio does not |
| Research Intelligence | `#/literature/similarity` | **Partial/Soon** | Similarity exists; a full intelligence surface does not |
| Publishing | `#/papers` | **Partial/Soon** | Submission tracking exists; publishing workflow does not |

Do not add a link to a route that does not exist. If the owner wants the full ten-item nav visible, the future items must be disabled with a reason.

---

## 8. Responsive rules

| Region | 1440 | 1024 | 768 | 360 |
|---|---|---|---|---|
| Rail | 248 px persistent | 220 px persistent | Drawer | Drawer |
| Utility bar | Full search + add + profile | Full search + add + profile | Search icon expands; add icon | Search icon; add icon; profile |
| Page head | Title + actions inline | Title + actions inline | Actions below deck if needed | Stacked; actions full width |
| Context | 300 px sticky rail | Horizontal 2-module strip | Collapsed disclosure | Bottom sheet |
| Feed | 640-780 px measure | Full width, max 74ch | Full width, 74ch | Full width |
| Feed title | 22 px | 22 px | 21 px | 19 px |
| Actions | One line | One line | One line + overflow | Two lines + overflow |
| Filters | One line | One line | One line, scroll | Horizontal scroll |
| Toolbar | Sticky | Sticky | Sticky | Sticky |

---

## 9. Open wireframe questions

1. Does the owner want the product identity in the left rail (recommended) or retained in a full-width masthead?
2. Should “Publishing” replace “Papers & submissions”, or sit beside it once a real publishing surface exists?
3. Is “Research Intelligence” the existing Literature & integrity page, or a new surface? Do not rename until the scope is agreed.
4. Should future nav items be visible as “Soon”, or hidden until they ship?
5. Should the first feed row be a larger “lead” item when personalisation is real, or should all rows stay equal?
6. Is a bottom-sheet context pattern acceptable on mobile, or should context be a separate route?
