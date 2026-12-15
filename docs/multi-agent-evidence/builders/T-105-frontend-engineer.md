# T-105 — Frontend implementation-readiness audit (Research Home)

**Task:** T-105 · **Agent:** frontend-engineer · **Worktree:** `D:\OPEN\research-home-phase0`
**Mode:** read-only audit. **No code was changed.** `research_hub/**` and `docs/design/research-home/**` were read, never edited.

---

## A. Evidence basis and method

This audit reads the live shell, not a prototype. Two facts shape every claim below:

1. **The stylesheet is append-only history.** Three design generations were added to one `style.css` rather than replacing one another. Which generation wins is decided per selector by source order, so the rendered page is a patchwork, not a system.
2. **The read budget truncated the stylesheet at line 914.** I therefore tag claims `[V]` (verified here), `[D]` (documented in an approved input, not re-read) and `[H]` (cascade hypothesis needing a browser). The winning feed block at `style.css:~1548-1573` is `[D]`; the Atlas/“research index” token blocks at `1-40` and `838-876` are `[V]`.

No renderer, screenshot or computed-style tool was available, so visual winners are described from the cascade, not from pixels. That distinction is carried into every finding.

---

## B. Winning cascade and duplicated token layers

### B.1 Three token generations, one runtime winner

| Gen | Light tokens | Dark tokens | Self-description | Runtime status |
|---|---|---|---|---|
| 1 — Atlas (parchment, navy, copper) | `style.css:6-23` **[V]** | `style.css:24-40` **[V]** | `style.css:1-4` **[V]** | **Fully dead.** |
| 2 — research index (chalk, pine, madder) | `style.css:838-858` **[V]** | `style.css:859-876` **[V]** | `style.css:831-836` **[V]** | Wins wherever Gen 3 is silent. |
| 3 — Evidence Desk (mineral white, teal) | `style.css:1247-1295` **[D]** | within same range **[D]** | — | Wins for every token it redefines. |

`UI_AUDIT.md:84` counts **seven** `:root` / `[data-theme="dark"]` blocks in the file. I directly confirmed four of them in lines 1-914.

### B.2 Why Gen 1 is dead — not merely “overridden in places”

`:root` and `[data-theme="dark"]` are single-specificity selectors, so for the same element the **last declaration in source order wins**. I compared the two light blocks name by name:

- Gen 1 declares **41** custom properties (`--bg` … `--radiusLg`, `style.css:6-23`).
- Gen 2 re-declares **all 41** of them (`style.css:838-858`) and adds five new names: `--rail`, `--railInk`, `--railMuted`, `--railLine` (`style.css:847`) and `--headerH:58px` (`style.css:857`).
- Gen 3 then redefines the palette again **[D]**.

Consequence: **no Atlas token can reach the rendered page.** The warm parchment `#F3EBDD`, navy `#173A5E` and copper `#B5653A` praised as the “ancestor” direction (`UI_AUDIT.md:74`) are dead bytes. Any Phase 1 work that “restores” them by adding a fourth block would leave three dead generations underneath and still inherit `--rail*`/`--headerH` from Gen 2 for every token it forgets to define.

The same applies to Gen 1 component rules that Gen 2 re-declares:

| Property | Gen 1 | Gen 2 (winner, **[V]**) | Effect |
|---|---|---|---|
| Body type | `15px/1.6`, background wash (`44-46`) | `15px/1.55`, `background-image:none` (`878-880`) | Wash removed, leading changes |
| Heading family | Georgia stack (`48-50`) | Constantia → Cambria → Georgia (`881-883`) | A different serif generation |
| `h1` size | `20px` (`51`) | `24px` (`883`) | Atlas scale dead |
| `.eyebrow` | uppercase, 700, `0.12em` (`55-56`) | no uppercase, 600, `0` tracking (`885-887`) | Label semantics inverted, silently |
| Nav model | horizontal 48 px rows (`145-152`) | 236 px tide column, 40 px rows (`891-908`) | Shell replaced |

**Readiness implication:** Phase 1 must *delete* `style.css:1-40` and `style.css:838-876`. Keeping them “for reference” guarantees a fourth generation of dead rules and makes every future diff ambiguous.

### B.3 Gen 3 is not only a palette swap

Gen 3 introduces at least one token the earlier blocks never defined — `--font-reading` — and `.feed-title` resolves through it (`UI_AUDIT.md:98`, `style.css:1556-1557` **[D]**). That means the live feed type stack is a *third* type decision layered on two earlier ones, and `DESIGN_SYSTEM.md:110-114` proposes yet another `--font-reading` value (Georgia first, not Cambria). A naive “swap the token value” therefore changes the publication typeface globally, including surfaces Phase 1 is not meant to touch.

### B.4 Contested components and their actual winners

| Component / property | Earlier declaration | Winning declaration | Runtime result |
|---|---|---|---|
| `.home-grid` columns | `1fr + 320px` (`633-634`) **[V]** | `636` (≤1080 one column) → `1548` → `1720` → `1733` → `1772` **[D]** | 320 / 300 / 308 / 286 px, varying per generation |
| `.feed-item` surface | panel + border + `--radius` + shadow (`672-673`) **[V]** | de-boxed intent (`1032-1071`) **[D]**, then re-boxed `1550-1554` **[D]** | **Rounded, shadowed card with hover lift** — not editorial row |
| `.feed-title` | `18px` (`682`) **[V]** | Constantia 21 px (`1053`) then Cambria 21 px (`1556-1557`) **[D]** | Serif 21 px desktop; 19 px ≤700 px (`1756-1780`) **[D]** |
| `.feed-item` mobile padding | `14px` at ≤640 px (`716`) **[V]** | Later unconditional block, later in source order **[H]** | The mobile rule is probably dead; later block wins at all widths |
| `.home-rail` / `.rail-card` | flex column, card (`639-640`) **[V]** | de-boxed (`1035-1036`) then re-carded (`1567-1569`) **[D]** | Rail is a card stack |
| `.empty-state` | centred block, no surface (`352-355`) **[V]** | Used *inside* `.card` (`714`, `736`, `752`) **[V]** | State UI is boxed, contradicting the feed |
| Tabs | `.section-tabs` (`237-242`) **[V]** | `.home-tabs` (`632`) **[V]** + late tab block **[D]** | One tab styled by three owners |
| Abstract disclosure | `.lit-abstract summary` (`453-455`) **[V]** | no project focus style; only `.pack-history summary:focus-visible` (`773`) **[V]** | UA default ring only |
| `body.modal-open` | `71` **[V]** | duplicate at `192` **[V]** | Harmless duplicate, but proof of append-only editing |
| `.notes-doc` | `355` **[V]** | `492` **[V]** | Same selector declared twice |

The decisive cascade fact for implementation: **a `max-width` media query carries no extra specificity.** `style.css:717` sets `.feed-title{font-size:16.5px}` inside `@media(max-width:640px)`, but `style.css:1556` sets 21 px unconditionally *later in the file*, and `style.css:1756-1780` then sets 19 px at ≤700 px **[D]**. The 16.5 px rule can never win. Any Phase 1 work that “fixes mobile” by editing the early block will appear to do nothing — the classic symptom of this file.


---

### B.5 `.home-grid` is declared nine times, and tablet position contradicts itself

`UI_AUDIT.md:107` lists nine `.home-grid` declarations: `633`, `636`, `1033`, `1146`, `1194`, `1548`, `1720`, `1733`, `1772`. I directly confirmed `633-634` and `635-638` (the 320 px rail and the ≤1080 single column).

The readiness problem is the **1041-1080 px band**, where the living generations disagree:

- `style.css:635-638` (≤1080 px) sets a **single column** *and* `.home-rail{order:-1}` — rail visually **above** the feed.
- `style.css:1720` (1041-1200 px) **[D]** sets **two columns**, `1fr + 286px`, later in source order.

At 1041-1080 px the later rule wins for `grid-template-columns`, so two columns return; but `order:-1` is a different property and is **not** overridden unless a later declaration resets it. If it survives, the rail becomes the first grid item and auto-places into the `1fr` track while the feed lands in the 286 px track — **feed squeezed to 286 px on the right, rail wide on the left**. `[H]`

- If true, this is a visible layout inversion in a 39 px-wide band.
- If a later block resets `order` (`1733-1735`, `[D]`), the rail instead jumps from *above* the feed at 1080 px to *below* it at 1040 px.
- Either way the tablet position of the context rail is **undecided in source**, not merely unpolished.

This must be settled in a browser before CSS is rewritten; it is the clearest proof that “append another media query” is unsafe here.

---

### B.6 Tokens are coupled to components, so a palette swap cannot produce the editorial result

Four couplings make the design system unimplementable by token replacement alone:

1. **One radius token, many meanings.** `--radius` is 10 px (`22`), then 8 px (`856`), then redefined **[D]**, and is consumed by `.card` (`221`), `.kcol` (`310`) and `.feed-item` (`672`). The proposal needs `0` for page content, `3px` for controls, `6px` for overlays *simultaneously* (`DESIGN_SYSTEM.md:195-198`). Radius is also hardcoded: `.btn` 9 px (`247`), modal panel 14 px (`196-198`), profile dropdown 12 px (`132`), skip link 9 px (`69`), `.stat` 10 px (`469`), `.rail-stats` 8 px (`647`), and pills at 999 px (`275`, `396`). Changing the token moves every consumer and leaves the hardcoded ones behind.
2. **Shadow is shared.** `--shadow` (`18-19`, `852-853`) is applied to `.card` (`222`), `.feed-item` (`673`), `.lit-item` (`446`) and `.toast` (`215`). “No shadow on page content” requires removing the declaration from component rules; editing the token would also debox overlays and cards outside Home.
3. **No spacing, type or elevation scale exists.** Neither light block defines `--space-*`, `--text-*`, `--font-*`, `--line-height-*` or `--z-*`. Type is fixed per component (`h1` 20 → 24 px; `.feed-title` 18 → 21 → 19 px). `z-index` is an ad-hoc ladder — 60 masthead (`80`), 70 nav dropdown (`169`), 80 profile/search (`130`, `163`), 200 toast (`212`), 250 modal (`193`), 300 auth (`358`), **500 skip link (`67`)** — so a focused skip link paints above an open modal.
4. **Five tokens exist only in Gen 2.** `--rail`, `--railInk`, `--railMuted`, `--railLine` (`847`) and `--headerH` (`857`) are consumed by the rail (`894`, `897`, `904-912`) and defined nowhere else in lines 1-914. If Phase 1 deletes `838-858` without redefining them, `background:var(--rail)` becomes transparent, rail text falls back to inherited ink, and `top:var(--headerH)` resolves to `top:auto` — **the spine stops sticking and loses its tide ground.**

### B.7 Partial replacement: `--brand` has three jobs

- Gen 1 (`9`): navy `#173A5E` — dark header, primary buttons, links, focus ring.
- Gen 2 (`841`): pine `#1E4B3D` — links, primary buttons, **and the global focus ring** (`263-264`).
- Proposal: teal `#155E63` for links/action, copper for focus (`DESIGN_SYSTEM.md:43-58`).

One `--brand` change therefore restyles auth, forms, tables, badges and the citation network together — exactly the regression `DESIGN_SYSTEM.md:450` warns about. The new blocks must define the **union** of Gen 1 + Gen 2 names (or delete every consumer in the same commit). Dark mode needs particular care: Gen 2 dark (`859-876`) redefines **no** `--radius*` because it inherits them from the light block, so a new dark block that copies only colours will lose radius, `--headerH` and `--rail*` again.

---

### B.8 Eleven breakpoints, seventeen queries, source-order dependency

Within lines 1-914 I counted **17 `@media` blocks**: 15 width queries, one `print` (`786`), one `prefers-reduced-motion` (`626`). Widths: 940 ×4 (`75`, `228`, `309`, `610`), 640 ×6 (`270`, `421`, `616`, `714`, `778`, `829`), plus 1080, 1040, 760, 700, 430. `UI_AUDIT.md` §8 adds 1200, 1041-1200, 900, 480 and 380 — **at least eleven distinct bands**, several only 1-40 px apart.

`DESIGN_SYSTEM.md:176-188` proposes seven differently bounded bands (1280 / 1180-1279 / 1024-1179 / 900-1023 / 640-899 / <640 / <400). Reconciling them is not a find-and-replace: choose one band set, rewrite the queries that own each region, delete the rest. Otherwise the 1041-1080 inversion is simply inherited.

One more source-order trap: `.home-rail{display:flex;flex-direction:column}` (`639`) is later given `display:grid` by the tablet block **[D]**, and `.home-rail{order:-1}` (`637`) may or may not be reset. The rail's display, order and track assignment are each owned by a different generation, so no single rule describes the tablet rail.

### B.9 Reduction for Phase 1

1. Delete `style.css:1-40` and `style.css:838-876`.
2. Define one light and one dark block containing at least the Gen 1 + Gen 2 union, including `--rail*` and `--headerH`.
3. Rewrite `.feed-item`, `.feed-title`, the feed state, `.home-grid` and the rail once against the new tokens; delete every earlier declaration of those selectors.
4. Never add a fourth `.home-grid` or a fourth `.feed-item`.
5. Use `DESIGN_SYSTEM.md:446-454` (“one token block, one feed section, audit unrelated surfaces”) as the acceptance test for the CSS change.

---

### B.10 Two selector traps a rewrite must not inherit

1. **Orphaned shell rules.** `index.html` has no `.masthead-nav` element: the header (`index.html:15-112`) contains only `.masthead-top`, and the navigation lives in `aside.side-rail` (`index.html:114-129`). Yet `style.css:145-146`, `167-175` and `181` style `.masthead-nav`, and `158-175` repositions `.topnav` as a masthead dropdown. Those rules match no current element — a fourth dead subsystem, and evidence that the shell was restructured in CSS without deleting the old structure. Phase 1 must delete them, not “fix” them.
2. **Specificity defeats the mobile nav toggle.** `@media(max-width:1040px) .topnav{display:none;…}` (`style.css:169-172`) has specificity (0,1,0). `.side-rail .topnav{display:flex;…}` (`style.css:898-899`) has (0,2,0) and therefore wins **regardless of source order**, with or without `.topnav.open` (`172`). If `#navToggle` (`index.html:17-21`, `aria-controls="topnav"`) only toggles `.open`, the rail nav never visually collapses at that breakpoint. `[H]` — confirm against `closeMobileNav` (`app.js:4026`) and the later ≤900 drawer rules (`1737-1749`, **[D]**). This is a keyboard risk as well: a nav the user believes is closed can remain focusable.

---

## C. Component boundaries

### C.1 What owns each homepage region today

| Implementable component | Markup owned by | Style owned by | Behaviour owned by |
|---|---|---|---|
| App shell + landmarks | `index.html:12-144` (`.app`, `header`, `aside`, `main`, `#view`, `#modalHost`, `#toastHost`) | `style.css:60-66`, `891` | none (static) |
| Utility bar | `index.html:15-111` | `style.css:79-189` **[V]** + later header block **~1177-1230 [D]** | `app.js:4004-4021` (settings `aria-current` only) |
| Contents rail | `index.html:114-129` | `style.css:891-912` **[V]** + `1428-1450` **[D]** | `app.js:4004-4021` (`setActiveNav`) |
| Page head | `app.js:1006-1014` (template string) | `style.css:229-231` **[V]** + late page-head block **[D]** | `renderHome` only |
| Feed toolbar / tabs | `app.js:1015-1018` | `style.css:237-242` + `632` **[V]** + late tab block **[D]** | `app.js:842-843`, `858-865`, `1024-1027` |
| Feed region | `app.js:1019-1022`, painted at `853` | inherits `.home-grid` only | `paintHome` (`839-856`) |
| Publication row | `app.js:635-673` | `style.css:672-718` **[V]** → `1032-1071` **[D]** → `1550-1554` **[D]** | `bindHomeDynamic` (`981-996`) |
| Author chip / follow | `app.js:619-633` | `style.css:686-712` **[V]** | `app.js:914-960` |
| Feed states (loading/empty/error) | `app.js:700-708`, `710-729`, `731-774`, **bypass at `873-874`** | `style.css:221-234`, `352-355` **[V]** | inside the three HTML functions |
| Context rail | `app.js:776-826`, host at `1021` | `style.css:639-668` **[V]** + `1567-1569` **[D]** | same functions |
| Provenance | `app.js:665` (row) and `816-825` (rail), plus `728` | `style.css:665`, `703-704` **[V]** | duplicated strings |
| Save action | `app.js:669` | `.btn` / `.btn-primary` (`247-260`) **[V]** | `app.js:896-912` |
| Toast / modal hosts | `index.html:143-144` | `style.css:193-218` **[V]** | `toast()` / modal code (not read) |

### C.2 The boundaries are not real boundaries yet

1. **`renderHome` is a monolith.** It resets state (`999-1002`), awaits two APIs (`1003`), emits page head + tabs + grid + feed host + rail in one template literal (`1006-1022`), then wires three separate event groups inline (`1023-1027`). Five components share one function and one string; none can be tested or changed independently.
2. **`paintHome` does four unrelated jobs** (`839-856`): toggles tab classes, writes the follow count, resets the refresh control, and replaces *both* the feed and the rail. Following one suggested author therefore re-renders the entire feed (`941`), even though no feed item changed.
3. **There is no feed-state component.** Six state renderings are inlined at `703-707`, `712`, `714-719`, `733`, `736-741`, `752-755`, and a seventh bypass at `873-874` writes `errBox()` straight into the feed area, discarding the tab chrome and the follow-management panel. This is the boundary Phase 1 must create first.
4. **Save state is not modelled.** The label comes from the click, not from data (`669` → `909-910`), and is not stored on the item. Any repaint resets “Saved ✓” to “Save to library” (`853`). There is no `aria-pressed` and no library-membership field in the item contract.
5. **Provenance is stated three times** — row footer `665`, rail source module `816-825`, disclaimer `728` — with different wording and no single source of truth. `DESIGN_SYSTEM.md:283-284` wants exactly one provenance line per row.
6. **Rail modules are hardcoded, including empty ones.** `homeRailHTML` always emits the deadlines card and prints a “No recorded deadlines” paragraph (`798-799`), contradicting “modules disappear when empty” (`HOMEPAGE_WIREFRAME.md:127`). There is no module registry; the four cards are literal strings.
7. **Binding is coupled to painting order.** `bindHomeDynamic` re-queries the whole document (`988`) after replacing the rail; it works today only because the rail is painted immediately before it. Two regions rendering the same `data-*` attribute would double-bind.
8. **A required component does not exist at all.** There is no feed toolbar: no filter field, no interest chips, no result count (`app.js:1015-1017` is the whole toolbar). `DESIGN_SYSTEM.md:266-271` and `HOMEPAGE_WIREFRAME.md:125` require one, and it must own tab semantics.

### C.3 Proposed Phase 1 boundaries (same three static files unless a contract approves splitting)

| Boundary | Responsibility | Must not do |
|---|---|---|
| `renderShell` | static landmarks + rail + utility bar | re-render on tab change |
| `renderPageHead` | eyebrow, title, deck, actions, interest line | contain the feed |
| `renderFeedToolbar` | tabs, filter, count; `role="tablist"`; URL/state sync | own feed loading |
| `renderFeedRegion` | owns `status` (`loading`/`ready`/`empty`/`error`/`unavailable`), `aria-busy`, live region, focus restore | build rows itself |
| `renderPublicationRow(item)` | pure markup: kicker, title, authors, venue, abstract, actions, provenance | attach listeners or read global state |
| `renderAuthorChip` | follow affordance with accessible name | mutate state |
| `renderContextRail(modules)` | render only non-empty modules from a typed list | print placeholder paragraphs |
| `renderStateNotice` | one component for stale/error/cooldown/refreshing | appear as a `.card` |
| `renderProvenance` | one source of source/time text | duplicate the rail copy |

The contract for these functions is the existing `/api/feed` envelope (`UI_AUDIT.md:150-160`) plus `homeState` (`591-598`). No new interface should be invented until the backend supplies library membership (for Save state) or paging (for Load more).

---

## D. Semantic, keyboard and focus risks in the current shell

Severity: **P0** blocks the Phase 1 design or violates a stated rule; **P1** materially weakens the result; **P2** polish. Evidence tags as in §A.

### D.1 Register

| ID | Risk | Evidence | Consequence | Sev |
|---|---|---|---|---|
| D-01 | **Feed tabs are plain links with no tab semantics.** No `role="tablist"`, no `aria-selected`, no `aria-current`; only a class toggle. | `app.js:1015-1017`, `842-843`, `858-865`, `999` | AT receives “link, link” with no selected state (4.1.2); tab state is not in the URL, so Back/Forward and reload lose it. | **P0** |
| D-02 | **Feed content is replaced silently.** `paintHome` overwrites `#homeFeedArea` and `#homeRail`; neither has `aria-live`, and the only live region is the toast host, unused for loads. | `app.js:853-854`; `index.html:144` | Tab switches, lazy loads and refresh completions are not announced (4.1.3). | **P0** |
| D-03 | **Repaint destroys keyboard focus.** Follow/unfollow call `paintHome`, which detaches the focused button; focus falls to `<body>`. | `app.js:941`, `977`, `853` | A keyboard user is thrown to the top of the document after every follow (2.4.3). See §D.3. | **P0** |
| D-04 | **Global focus ring is near-invisible on the tide rail.** Ring uses `var(--brand)`; rail background is `var(--rail)`. Both are near-black greens (`#1E4B3D` on `#14251F`). | `style.css:263-264`, `892-895`, `841`, `847` | Rail links cannot be seen to have focus (2.4.7; 3:1 non-text). No `--focus-on-dark` token exists in either observed block. | **P0** |
| D-05 | **Dead developer link shipped in the account menu** to `http://127.0.0.1:8501`. | `index.html:105-106` | Dead on any deployed host and exposes local infrastructure; also violates “every visible action works or is explicitly unavailable”. | **P0** |
| D-06 | **Sticky header height is not represented by `--headerH`.** `--headerH:58px`, but the header is `masthead-top` plus a second `masthead-nav` row, and its height changes at ≤1040 px. | `style.css:857`, `80-83`, `167-175`, `892-895` | Rail `top`/`height` drift under the header; focus targets can be obscured (2.4.11) and the rail can double-scroll. | P1 |
| D-07 | **No `scroll-margin-top` for anchored headings**; smooth scrolling is global. | `style.css:43`, `67-70`; absence across 1-914 | In-page targets and the skip link can land under the sticky header (2.4.11). | P1 |
| D-08 | **Visual/DOM order diverge on tablet.** DOM is feed then rail; `order:-1` moves the rail above it. | `style.css:635-638`; `app.js:1019-1022` | Keyboard order disagrees with reading order (1.3.2/2.4.3); plus the possible 1041-1080 column inversion (§B.5). | P1 |
| D-09 | **Every publication is an unnamed `article` landmark.** | `app.js:646` | 20 unnamed landmarks add noise to the landmark list (1.3.1); an `aria-labelledby` to the title is missing. | P1 |
| D-10 | **Rail module headings and publication titles share `h3`.** | `app.js:654` vs `783`, `793`, `802` | The heading outline cannot distinguish a paper from a rail module (2.4.6). | P1 |
| D-11 | **Save state is ephemeral and unlabelled.** Label is set from the click; no `aria-pressed`, no data field; repaint resets it. | `app.js:669`, `909-910`, `853` | “Saved ✓” silently reverts on the next follow/refresh; AT cannot tell state (4.1.2). | P1 |
| D-12 | **`<summary>` for abstracts has no project focus style.** Only `.pack-history summary` has one. | `style.css:453-455` vs `773`; used at `app.js:658` | Depends on UA default ring; inconsistent with the rest of the app (2.4.7). | P1 |
| D-13 | **ORCID link name is the two characters “iD”.** `title` is the only expansion. | `app.js:624-625` | Accessible name is ambiguous and sometimes not announced (2.4.4/4.1.2). | P1 |
| D-14 | **Unavailable icon buttons look fully live.** Bell and mail are normal icon buttons; unavailability is explained only after activation. | `index.html:58-71`; dialogs at `app.js:197-240` **[D]** | Sighted users cannot predict the dead end; `title` is not a reliable status channel (3.3.1). | P1 |
| D-15 | **`document.title` never changes and carries the excluded brand.** Route titles exist only in the sr-only `h1`. | `index.html:8`; `app.js:3982-3988`, `4032`; no assignment in `4023-4056` | Multi-page/SPA navigation is not identifiable in a tab list or AT page list (2.4.2); HAXNO is surfaced on every route. | P1 |
| D-16 | **`html{scroll-behavior:smooth}` is not disabled for reduced motion.** The only `prefers-reduced-motion` block targets the citation graph. | `style.css:43`, `626-629` | Motion-sensitive users still get animated scroll (2.3.3). | P1 |
| D-17 | **Route progress animation has no reduced-motion stop in the observed ranges.** | `UI_AUDIT.md:193`; `style.css:1453-1455` **[D]** | 2.3.3 risk; verify in Phase 1. | P1 |
| D-18 | **Errors are announced politely.** Toasts, including `toast(err)`, go to `role="status" aria-live="polite"`. | `index.html:144`; `app.js:831`, `891` | A failed refresh can be missed; errors want `alert`/assertive or a persistent inline notice (4.1.3). | P2 |
| D-19 | **Refresh uses `disabled` while focused.** | `app.js:882` | The focused control leaves the tab order and can lose focus mid-action (2.4.3); `aria-disabled` is the safer pattern already styled at `style.css:251`. | P2 |
| D-20 | **Skip link sits above the modal** (`z-index:500` vs `250`). | `style.css:67-70`, `193` | A focused skip link paints over an open dialog; no modal focus trap was verified. | P2 |
| D-21 | **`#view:focus{outline:none}`** removes the ring for programmatic focus; only `:focus-visible` restores it. | `style.css:65-66`, `app.js:4053-4055` | If focus lands on `main` after a route error, there may be no visible indicator (2.4.7). | P2 |
| D-22 | **Native `confirm()` for unfollow and demo clearing.** | `app.js:964`, `4059` | Keyboard-accessible but blocking, unstyleable and not localised to the design language. | P2 |
| D-23 | **Following count is injected into the tab name with no announcement.** | `app.js:846-847` | The name changes silently; acceptable, but should be a polite status if used as feedback. | P2 |
| D-24 | **No skip link to the feed.** The only skip target is `#view`. | `index.html:13`, `137` | With 20 cards the rail and later content are far away; a “skip to results” is required by the design’s own toolbar plans. | P2 |

Two colour claims need measurement in Phase 1: `--muted` on `--bg` at 10.5-12.5 px (`style.css:53`, `669-670`), and the focus ring above. `DESIGN_SYSTEM.md:31-58` supplies tested pairs for the **proposed** palette, not for the current one — they must not be quoted as evidence for the live theme.

### D.2 What a keyboard user actually traverses

In DOM order: skip link (`13`) → brand (`22`) → global search input and button (`38`, `41`) → add paper (`45`) → notifications (`58`) → messages (`65`) → theme (`72`) → settings (`76`) → profile (`85`) → six rail links (`118-123`) → page-head “Discover literature” and “Refresh feed” (`1011-1012`) → two tabs (`1016-1017`) → **then the feed, card by card**.

Each card contributes a dozen or more stops: title link (`655`), abstract summary (`658`), up to four ORCID links (`624`), up to four follow buttons (`629`), DOI (`667`) and Save (`669`). With the 20-item cap (`UI_AUDIT.md:89`), the context rail — including “Researchers to follow” and its Follow buttons (`805-811`) — sits **after roughly 100+ tab stops**. The rail is visually sticky beside the feed, but keyboard-reachable only at the end. That is a concrete 2.4.3/1.3.2 burden, not a hypothetical.

On the Following tab the same problem repeats behind a management panel (`756-760`) whose Unfollow buttons (`748`) precede the feed.

### D.3 Focus timeline for a follow action

1. Focus is on “+ Follow” in card 3 (`app.js:629`).
2. `homeFollow` disables it (`932`) and awaits the POST (`934`).
3. On success it calls `homeApplyFollow` then `paintHome` (`940-941`).
4. `paintHome` replaces `#homeFeedArea.innerHTML` (`853`) and `#homeRail.innerHTML` (`854`).
5. The focused node is detached; the browser moves focus to `<body>`.
6. The toast announces the outcome (`938-939` → `index.html:144`), but the reading position is gone; the next Tab starts at the skip link.

The same happens on Unfollow (`977`) and on suggestion follows (`988-989` → `941`). Save does **not** repaint (`910`), so focus survives there — adjacent actions behave inconsistently.

### D.4 Already correct — do not regress

- Skip link (`index.html:13`, `style.css:67-70`).
- `aria-current="page"` on primary nav and settings (`app.js:4011-4019`).
- `aria-busy` on the route container (`app.js:4035`, `4054`).
- Live-region toast host (`index.html:144`).
- Landmarks: `header`, `nav`, `aside`, `main`, `article` (`15`, `117`, `115`, `137`, `646`).
- Icon-only buttons carry `aria-label` and `title` (`51`, `59`, `66`, `73`, `77`); decorative SVGs are `aria-hidden`.
- External links use `rel="noopener"` (`624`, `655`, `667`).
- `aria-disabled` styling hooks already exist (`style.css:251-256`) and should be used for “Soon” items rather than inventing a new disabled style.
- View transitions are skipped under reduced motion (`app.js:4042-4043`).

---

## E. Feed state obligations

“Unavailable” is treated in two senses, because the brief uses both: **data unavailable** (provider failed, quota exhausted, cache only) and **capability unavailable** (a feature not yet built — Add to project, Load more, notifications).

### E.1 State inventory as built

| State | Where it lives today | What the user sees |
|---|---|---|
| Loading (latest) | `app.js:712` | `.card` containing “Loading research feed…” — effectively unreachable, because `renderHome` awaits `/api/feed` before painting (`1003-1006`) |
| Loading (following) | `app.js:733` | `.card` containing “Loading followed researchers…” — reachable via lazy load (`1029-1031`) |
| Ready | `app.js:720-728`, `725-727` | status prose + rows + disclaimer |
| Empty (no match) | `app.js:714-719` | `.card.empty-state`, heading + two paragraphs |
| Empty (provider returned nothing) | `app.js:715-717` | same card, different sentence |
| Empty (no follows yet) | `app.js:735-741` | `.card.empty-state` + “Browse latest works” button |
| Error (no cache) | `app.js:700-708` | `.notice.bad` with “nothing is simulated”, appended above the empty or rows |
| Error (with cache) | `app.js:703-707` + `725-727` | stale sentence + cached rows, but the row provenance/time is in a separate line (`691-698`) |
| Stale/follow-list changed | `app.js:761-764` | `.notice` + “Refresh following feed” |
| Refreshing | `app.js:882` | button label changes to “Refreshing…”, `disabled=true` |
| Cooldown | `app.js:691-698`, `832-833` | stated in the status prose; reported again only after a refused refresh |
| Lazy-load failure | `app.js:873-874` | `errBox()` **replaces** the feed area — tab chrome and follow panel disappear |
| Capability unavailable | `index.html:58-71` (bell/mail), `index.html:105-106` (Command Center), absent (Add to project, Load more) | inconsistent: modal after click, live dead link, or nothing |

### E.2 Obligations

| State | Trigger | Must show | Must announce | Must offer | Current gap |
|---|---|---|---|---|---|
| Loading | Feed region painted without data, or refresh in flight | Skeleton rows in feed geometry, or the previous rows kept in place | `aria-busy="true"` **on the feed region** + visually hidden “Loading research feed” | — | Busy is only on `#view` (`4035/4054`); the `.card` loading (`712`, `733`) contradicts the no-card rule |
| Ready | `items.length > 0` | Rows + one status sentence + provenance + disclaimer | Polite count/“Updated” message | Filter, refresh | No live message; no toolbar; an empty `disclaimer` string would still emit a bordered `.notice` box (`app.js:728`, `style.css:462-464`) |
| Empty — no match | `items.length === 0`, no provider error | Serif heading, one sentence naming the window, one action | `role="status"` | Search literature / adjust terms | Inside `.card` (`714`); not announced |
| Empty — provider nothing | `items.length === 0`, `errors` present | Same, but says the provider returned nothing **and** that nothing was simulated | `role="status"` | Retry | Same card; the distinction is correct (`715-717`) and must be kept |
| Empty — no follows | `following.follows.length === 0` | Explanation of private local follows + primary action | `role="status"` | Browse latest | Inside `.card` (`736`); action is a button-styled link inside the card |
| Error, no cache | Fetch rejects, or `errors` with no items | Inline notice: provider, humanised reason, retry; **no rows** | `role="alert"` (or a persistent status) | Retry | `errBox` vs `.notice.bad` are two different components (`700-708`, `873-874`) |
| Error, with cache | `stale && items.length > 0` | Notice + rows + explicit cache timestamp in the notice itself | `role="alert"` | Retry | Timestamp lives in a separate line (`691-698`); acceptable but should be merged |
| Refreshing | POST in flight | Existing rows stay; button says “Refreshing…” | Polite “Refreshing feed” | — | Uses `disabled` and no message (`882`); scroll position is preserved only because rows are not replaced until success |
| Cooldown | `cooldown_seconds > 0` | Control shows “Available in N min” **before** activation | — | — | Only after a refused click (`832-833`); the button looks ready |
| Unavailable capability | Feature not built | `aria-disabled="true"` + visible one-line reason | — | — | Bell/mail explain only after activation (`58-71`); Add to project missing; Command Center is a live dead link (`105-106`) |

### E.3 Never rules

1. **Never render a row that was not in the response.** The current code obeys this; keep it.
2. **Never replace a populated feed with an error box.** `app.js:873-874` does; fix it to `renderStateNotice` above the retained content.
3. **Never show a skeleton or spinner without a busy state and a text alternative.** `aria-busy` alone is not an announcement.
4. **Never present a live-looking control for a capability that cannot act.** Use `aria-disabled` plus a reason, as `style.css:251-256` already supports.
5. **Never rely on colour or an icon for stale/error.** Every state needs a sentence.
6. **Never swap the region under keyboard focus without restoring it.** Capture the focused control’s `data-*` identity and item index before repaint; preferably update the affected chip in place instead of repainting 20 cards for one follow.
7. **Never state a metric or a count that the envelope did not contain.**

### E.4 One owner, derived status

Phase 1 should introduce a single derived value, e.g. `feedStatus(r)` returning `loading | ready | empty | error | unavailable`, plus orthogonal flags `stale`, `refreshing`, `cooldown`. `renderFeedRegion` consumes it; `paintHome` may not write `innerHTML` directly. Announcements should name the tab (“Following feed loaded, 6 works”) so the live region is intelligible after a tab switch.

Copy must remain in the existing voice: state the source and window, say plainly when the provider returned nothing, and never imply that missing data was estimated. The current sentences at `716`, `705` and `754` are the model to preserve.

---

## F. Verdict, sequence and falsifiers

### F.1 Verdict

The current homepage is **not implementation-ready for a visual Phase 1** in the sense the brief requires. It is *readable and honest*, but it is not a system: the winning look is produced by the third generation of an append-only stylesheet, the feed is carded by a late block that contradicts the editorial layer underneath it, the tabs are not tabs, the feed has no state owner, and a follow action destroys keyboard focus. Any Phase 1 that starts by styling components will inherit all five.

**Blockers, in order:**

1. Token consolidation (delete Gen 1 and Gen 2; define one light/dark block with the union, including `--rail*` and `--headerH`).
2. One feed component block, replacing `672-718`, `1032-1071` and `1550-1554`; no fourth generation.
3. A single `FeedState` owner with `aria-busy`, a live region and focus restoration.
4. Tab semantics and addressable state.
5. Focus ring that is visible on the tide rail, and a sticky-header offset that matches the real header height.

### F.2 Ordered Phase 1 sequence

1. **Browser reconnaissance before any CSS edit.** Measure computed `grid-template-columns` and `order` at 1440, 1200, 1080, 1041, 1040, 1024, 768, 640, 430 and 360 px; record the real masthead height at each; capture focus-ring pixels on the rail. This settles §B.5 and D-04/D-06 and costs one pass.
2. **Tokens.** Delete `style.css:1-40` and `838-876`; write one light and one dark block containing the union of the 41 Gen-1 names, the 5 Gen-2 names (`--rail`, `--railInk`, `--railMuted`, `--railLine`, `--headerH`) and the new `--space-*`, `--text-*`, `--radius-*`, `--focus*` sets from `DESIGN_SYSTEM.md`. Delete the third palette layer **[D]**.
3. **Feed CSS.** Rewrite row, title, provenance, toolbar, rail module and state in one section against the new tokens; delete the three earlier declarations of each. No `.feed-item` may retain `--shadow` or `--radius`.
4. **`FeedState` extraction.** Derive `loading | ready | empty | error | unavailable`; add one polite live region inside the feed region; retain rows on stale/error; replace the `errBox` bypass at `873-874`.
5. **Tabs.** `role="tablist"`/`role="tab"`, `aria-selected`, Arrow/Home/End keys, and one source of truth for the active tab (hash or state, not both).
6. **Focus restoration.** After follow/unfollow, restore focus to the same author’s control (or update the chip in place); after refresh, keep focus on the refresh control using `aria-disabled`, not `disabled`.
7. **Rail and actions.** Module registry that hides empty modules (removes `798-799` placeholders); decide the KPI strip with the owner; add `Cite`/`Open`/`Add to project` only when the backend can support them, otherwise render `aria-disabled` with a reason.
8. **Naming and nav.** Once the owner approves the product name and the “Soon” nav model, change `index.html:6,8,30` and `app.js:4032`, and set `document.title` per route.

### F.3 Acceptance checks for the Phase 1 commit

- Source contains exactly **one** light and **one** dark token block; `--rail`, `--railInk`, `--railMuted`, `--railLine`, `--headerH` are defined in it.
- `.feed-item` and `.feed-title` each appear in exactly one component block.
- Keyboard script: follow, unfollow, save, tab switch, refresh, error retry — focus is never lost to `<body>`; every result is announced once.
- Tab state survives reload and Back, and exposes `aria-selected`.
- Focus ring measured ≥3:1 against every background it can appear on, including the rail.
- Screenshots at 1440/1080/1041/1024/768/640/360 show no column inversion, no horizontal scroll, and the header never overlaps a focused heading.
- Reduced motion: no smooth scroll, no progress animation, no view transition.
- Dark theme checked on home, state, toolbar and rail; no half-theme.

### F.4 What would falsify this audit

- A later block resets `.home-rail{order}` at 1041-1080 (would replace the inversion hypothesis with a different discontinuity, §B.5).
- `style.css:1550-1554` re-declares mobile padding after `716` (would make the mobile padding rule dead in a different direction).
- `document.title`, `scroll-margin-top` or a reduced-motion rule exists outside the ranges I read (`style.css:915+`, `app.js` outside 580-1039/3960-4077).
- The third token layer already defines `--space-*`/`--text-*`, which would reduce the token work but not the duplication finding.

Each is checkable in Phase 1 in minutes; none would change the verdict that the file must be consolidated rather than appended to.

---

## 1. Task ID

**T-105** — “Frontend implementation-readiness audit for Research Home”, priority P1, assigned to `frontend-engineer`, status `IN_PROGRESS` when the read began. Objective: identify the hazards a Phase 1 implementation must resolve — CSS cascade duplication, semantic/accessibility risks, feed state coverage and component boundaries — without implementing or editing the prototype. Contract: `.handoff/tasks/T-105.json`. Restricted inputs (`.env*`, `data/documents/**`, `data/*.db`, `research_hub/**`) were read-only or untouched.

## 2. Work completed

Audited the live Research Hub shell against the three approved design inputs. Delivered:

1. **Winning cascade + duplicated layers** — identified three token generations, proved the Atlas palette (`style.css:1-40`) is fully runtime-dead, and named the late component block (`style.css:~1548-1573`) that re-boxes the feed and rail against the editorial intent at `style.css:1032-1071`.
2. **Component map** — decomposed the homepage into thirteen current owning sources (§C.1) and nine proposed boundaries (§C.3), naming the existing HTML/CSS/JS owner and line range for each.
3. **Semantic/keyboard/focus risk register** — 24 concrete findings tied to specific lines, each with consequence and severity, not generic advice.
4. **Feed state obligations** — a state matrix covering loading, empty (two causes), error with/without cache, stale, refreshing, cooldown, and capability-unavailable, plus the “never” rules.
5. **Implementation-readiness verdict and ordered Phase 1 work list** — delete-don't-append instructions and a verification plan.

No implementation was attempted. No file outside this report was written.

## 3. Files inspected

| File | Read | Notes |
|---|---|---|
| `.handoff/tasks/T-105.json` | 1-78 | Whole contract. |
| `AGENTS.md` | repository instructions | Constraints, commands, honesty rules; no edit. |
| `docs/design/research-home/UI_AUDIT.md` | 1-268 | Whole file; prior audit used as cross-check, not authority. |
| `docs/design/research-home/DESIGN_SYSTEM.md` | 1-466 | Whole file; token/component proposal. |
| `docs/design/research-home/HOMEPAGE_WIREFRAME.md` | 1-385 | Whole file; regions, states, nav inventory. |
| `research_hub/static/index.html` | 1-147 | Whole shell. |
| `research_hub/static/style.css` | 1-914 | **Truncated by tool output cap**; 915-end not re-read. |
| `research_hub/static/app.js` | 580-1039, 3960-4077 | Home feed + router only; ~3,300 lines not re-read. |

Not read, per contract: `.env*`, `data/documents/**`, any `data/*.db`, Python sources (`homefeed.py`, `db.py`). No shell, so no `git status`.

## 4. Files changed

**None except this report.** `.handoff/agents/frontend-engineer/T-105.md` is the only file written. `research_hub/**` untouched, `docs/design/research-home/**` untouched, no design doc edited, no test, no config, no token, no CSS, no JS. **No code was changed.**

## 5. Decisions made

1. **Evidence is tagged, not assumed.** `[V]` = read this session; `[D]` = documented in an approved input but not re-read; `[H]` = cascade hypothesis needing a browser/computed-style check. Because `style.css` truncated at line 914, the winning layer at ~1548-1573 is `[D]`, not `[V]`.
2. **Delete, never append.** Any Phase 1 token work that appends a fourth `:root` or fourth `.feed-item` block is rejected: it leaves three dead generations and silently inherits unstyled tokens.
3. **The existing stack stands.** Vanilla HTML/CSS/JS; no React, no build step, per `AGENTS.md` and `UI_AUDIT.md:45`.
4. **No test claim is made.** The contract made `node --check` optional; the orchestrator forbade shell access, so it was not run and no result is invented.
5. **Uncertainty is preserved.** The 1041-1080 px rail/column inversion is labelled `[H]`, not reported as a proven bug.

## 6. Tests executed

**None.** The task permitted an optional `node --check research_hub/static/app.js`; this subagent was explicitly told “do NOT use shell”, so it was not executed. No pytest, no server start, no browser render, no axe/Lighthouse, no `scripts/agent_handoff.py` validation (orchestrator-owned).

## 7. Actual test results

**No tests were executed, therefore no result is claimed.** Nothing in this report should be read as “tests pass”. The only verified outputs are the source reads listed in §3.

## 8. Limitations

1. **Read budget exhausted (8/8).** `style.css` returned lines 1-914 of ~1,851+; the winning feed/rail block, third token layer and late responsive rules were taken from `UI_AUDIT.md` (`[D]`).
2. **`app.js` sampled.** Only the home-feed region and the router were read; auth, modals, notifications/messages dialogs, and non-home routes were not.
3. **No render, no screenshots, no computed styles.** Contrast, cascade winners and the `order:-1` grid inversion need a browser in Phase 1.
4. **No dark-theme review.** Both observed dark blocks were read as tokens only; no rendered dark state was assessed.
5. **Backend not inspected.** `/api/feed` envelope and error semantics are taken from `UI_AUDIT.md:150-160`; `homefeed.py` was out of contract.
6. **Line numbers beyond 914 are documentary.** They carry `[D]` and were not re-verified this session.

## 9. Dependencies

1. **Owner approvals (5 open):** stack, product name, nav scope (“Soon” vs hidden), removal of the KPI strip, dark-mode maintenance — `UI_AUDIT.md:220-227`, `DESIGN_SYSTEM.md:458-466`.
2. **A Phase 1 implementation contract** naming allowed paths (the current app is three static files served as-is; no build step) and the one-token-block rule.
3. **Stable `/api/feed` contract** — the UI depends on `mode`, `items[]`, `errors`, `cached`, `stale`, `cooldown_seconds`, `follows`, `suggested_authors`, `disclaimer`.
4. **Absent project model** — `Add to project` must stay unavailable with a reason until a route and table exist.
5. **Orchestrator validation** via `scripts/agent_handoff.py`, and an independent review of this report.

## 10. Recommended next action

1. Have the orchestrator validate this report with `scripts/agent_handoff.py`; block Phase 1 if §2.2-§2.4 acceptance evidence is disputed.
2. Issue the Phase 1 contract as **one token block + one feed block, deleting** `style.css:1-40`, `style.css:838-876` and the superseded component generations — never appending.
3. Require a browser check at 1440/1080/1041/1024/768/360 px **before** CSS is rewritten, to settle the `order:-1` inversion (`style.css:635-638`) and the sticky-header height mismatch (`--headerH:58px` vs a two-row masthead).
4. Extract `FeedState` first (loading/empty/error/unavailable + live region + focus restore) so later visual work cannot re-invent the state UI inside `paintHome`.
5. Fix the three accessibility blockers with the same commit as the feed rewrite: tab semantics, announced content swaps, visible focus on the tide rail.
