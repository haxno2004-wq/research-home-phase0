# Veriloquy — brand identity v0.2 (superseded)

> **Superseded 2026-12-04.** The owner rejected the Veriloquy name as a poor fit
> for the research website. Do not use the name, domain or Folded V wordmark for
> new public material. This file is kept as history. The replacement search is in
> [`NAMING_AUDIT.md`](NAMING_AUDIT.md); **HAXNO Research Hub** remains the product.
>
> **Owner selection 2026-12-04:** **Evidencefold** for the parent/studio only.
> It is **not cleared, purchased or reserved**, and all name execution is
> **deferred until project revenue** (no search, domain, logo or registrar
> spend). See [`NAMING_DECISION_MEMO.md`](NAMING_DECISION_MEMO.md) and
> [`../docs/07_zero_spend_finalization.md`](../docs/07_zero_spend_finalization.md).

Status: **rejected by the owner on 2026-12-04; Evidencefold is the working name,
execution deferred.** Veriloquy is not a registered company name or trademark. Do
not use it for new material; this file is a historical record and the
verification checklist below is no longer the adoption path.

This v0.2 identity superseded the v0.1 **HAXNO Labs** proposal on 2026-12-01; it is
now itself superseded by the 2026-12-04 rejection. The old `haxno-labs-*.svg`
files stay in this folder as history only. **HAXNO Research Hub** remains the
flagship product name.

## Decision

- **Studio name:** ~~Veriloquy~~ **rejected 2026-12-04; Evidencefold is the working name, execution deferred**
- **Descriptor:** A Technology Lab
- **Flagship product:** HAXNO Research Hub
- **Umbrella project:** HAXNO AI Command Center
- **Logo concept:** the **Folded V** — on hold; do not adopt it until Evidencefold
  is cleared and the wordmark is redesigned (see `NAMING_DECISION_MEMO.md`)

The historical rationale read *veri-* (truth, evidence) + *-loquy* (speech,
discourse): evidence-led discourse, which is what the Research Hub is for. The
owner did not accept that fit; the rationale is kept only as a record.

The mark keeps the app's existing palette and the coral "reference marker" idea,
but the letterform is new: two folded planes form a V whose lower point is a pen
nib. It has to work at 24 px as a favicon, so the geometry is four flat shapes
with no strokes, gradients or fine detail.

## Files

| File | Purpose |
|---|---|
| `veriloquy-logo.svg` | Primary horizontal lockup, light backgrounds (760 × 200) |
| `veriloquy-logo-dark.svg` | Primary horizontal lockup, dark backgrounds |
| `veriloquy-logo-compact.svg` | Compact lockup without descriptor (600 × 128) |
| `veriloquy-logo-compact-dark.svg` | Compact lockup for dark backgrounds |
| `veriloquy-mark.svg` | Square mark: favicon, app icon, social avatar (128 × 128) |
| `veriloquy-mark-dark.svg` | Square mark for dark backgrounds |
| `preview.html` | Local visual preview and usage sheet (v0.2) |
| `verify.html` | Frames `preview.html` at 360 / 768 / 1024 / 1440 px |
| `haxno-labs-*.svg` | **Superseded** v0.1 proposal, kept for history only |

All assets are plain SVG with editable text, no external fonts, images or
scripts. The wordmark uses the Windows system stack `Bahnschrift` → `Segoe UI` →
`Arial`, so it will **not** render identically on Linux, macOS, Android or iOS.
Before a public launch, either outline the wordmark or license/bundle an open
font (Inter and IBM Plex Sans are both OFL) and re-export.

## Palette

| Role | Hex | Use |
|---|---|---|
| Deep tide | `#15313A` | Primary ink, mark field, dark backgrounds |
| Teal | `#0F626B` | Secondary brand colour, links, mark plane on parchment |
| Coral | `#C76B4D` | The nib, rules and accents only |
| Parchment | `#F7F4EE` | Mark field on dark, primary light background |
| Muted ink | `#5B6B6E` | Descriptor text on light |
| Light teal | `#8FD0D4` | The right-hand V plane on tide |
| Light muted | `#B9C7C8` | Descriptor text on dark |

Coral is an accent, not a text colour: `#C76B4D` on parchment is about 3.4:1,
below the WCAG AA threshold for small text. Use tide or teal for text and reserve
coral for the nib, the short rule and large marks.

## Construction

- **Mark:** 128 × 128 canvas, corner radius 28. Left plane
  `M24 24 H52 L76 104 H48 Z` in parchment (tide on the dark variant); right plane
  `M104 24 H76 L52 104 H80 Z` in light teal (`#0F626B` on the dark variant);
  coral nib `M64 64 L76 104 H52 Z`.
- **Primary lockup:** 760 × 200. Mark at 128 units placed at (24, 36); wordmark
  baseline 112, size 78, tracking 6; coral rule 44 × 3 at y 130; descriptor
  baseline 158, size 17, tracking 4.4.
- **Compact lockup:** 600 × 128. Mark scaled 0.75 and placed at (16, 16);
  wordmark baseline 84, size 60, tracking 4.
- **Clear space:** at least one arm's width, about 20% of the mark (26 units at
  the 128-unit size), on every side. Never crowd the mark.
- **Minimum sizes:** mark 24 px; compact lockup 240 px wide; primary lockup
  560 px wide. Below those, step down to the next size.
- **Do not** stretch, rotate, outline, bevel or add shadows, gradients or glows;
  recolor outside the palette; or separate the nib from the V.
- On photography or a busy background, place the lockup on a solid parchment or
  tide panel; never on noise.

## Verification checklist (required before public use)

Facts below were checked on **2026-12-01** and must be rechecked at the source
before launch. None of this is legal advice or clearance.

1. **Entity** — decide the legal form (sole proprietorship, LLP, private limited)
   and register the trade name in the owner's jurisdiction. UK Companies House had
   no matching "Veriloquy" record that day; that does not register anything.
2. **Trademark** — commission a search in the relevant classes (at least class 9
   for software and class 42 for SaaS/research services; consider 35 and 41 if the
   studio later offers business or education services). Trademarkia showed zero
   USPTO hits on the wordmark, which is a lead, not a clearance. A similarly named
   **Veriloquent Inc.** consultancy exists; check for confusion risk with an IP
   lawyer.
3. **Domain** — `veriloquy.com` was registered on 2025-10-31 through Cloudflare
   with privacy protection and had no live DNS. `veriloquy.io`, `.ai`, `.dev`,
   `.org` and `.in` returned RDAP 404, which is **not** proof they are available.
   Confirm at a registrar before writing a domain into any page.
4. **Handles and email** — the GitHub handle `veriloquy` exists as an empty
   placeholder; LinkedIn and YouTube returned 404; X and Instagram could not be
   verified. Reserve the handles and a domain email before announcing.
5. **Record the decision** — once cleared, add the registration details and
   clearance date here. Never invent a registration number.

## Adoption (on hold)

These steps applied to the rejected Veriloquy identity. Do not adopt these assets
until a replacement name and mark are chosen. The app header and favicon still
use the in-app outlined mark.

1. ~~replace the header mark and favicon with `veriloquy-mark.svg` and its dark
   variant~~ — on hold;
2. ~~add the primary lockup to the future static showcase site~~ — on hold until
   the parent name is chosen (`COMPANY_SITE_PLAN.md`);
3. keep "HAXNO Research Hub" as the product name; the parent byline is pending;
4. do not add fake client logos, awards, registration numbers or testimonials.

Prepared 2026-12-01; marked superseded 2026-12-04. Brand assets are original
geometric artwork; the name, domain and trademark still need the checks above.
