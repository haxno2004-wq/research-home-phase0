# FREEBUFF_T-104 — Independent verification report

## 1 Task ID

T-104. Isolated review of two claims against `style.css` (1,851 lines), cross-referenced with `UI_AUDIT.md` and `DESIGN_SYSTEM.md`. No repository, app runtime, or private data was available in this copy.

## 2 Work completed

- Read `TASK.md`, `UI_AUDIT.md` (268 lines) and `DESIGN_SYSTEM.md` (466 lines) in full.
- Read the editorial feed layer at `style.css:1031-1071` and the later component layer at `style.css:1530-1619`, plus the responsive/print tail at `style.css:1838-1851`.
- Located every `.feed-item`, `.feed-list` and `.home-grid` declaration with `grep -n` to establish source order and specificity, and confirmed the stylesheet has no `@layer` rules.
- Recomputed every light-theme WCAG 2.x ratio cited for the four requested pairs, plus seven neighbouring pairs as a consistency cross-check, using the WCAG relative-luminance formula (`python`, stdlib only).
- Confirmed whether the proposed Reading Room tokens exist in `style.css` at all.

Claim 1 **verified**. Claim 2 **verified** as an arithmetic and internal-consistency claim; it does not describe the current stylesheet (see §8).

## 3 Files inspected

- `style.css` — 1,851 lines: `:root` blocks at 6, 838, 1247; dark theme at 24, 859, 1296; editorial feed layer 1031-1109; late component layer 1530-1619; responsive tail 1723-1835; motion/print 1838-1851.
- `UI_AUDIT.md` — claims under test (§§3, 4.1, 5/P1-12, 10, 13) and the cross-review record.
- `DESIGN_SYSTEM.md` — §2.1 light theme token table and its rules, §7 accessibility standard.
- `TASK.md` — scope definition.

## 4 Files changed

- `FREEBUFF_T-104.md` (created, this report). No other file was edited; `style.css` and both docs are unmodified.

## 5 Decisions made

1. Treated the task's "approximately lines 1548-1554" and "1032-1071" as block ranges, and cited the exact declarations inside them: de-box at `style.css:1049-1050`, re-box at `style.css:1550-1552`, hover lift at `1553-1554`. Line 1032 is a section comment, not a rule.
2. Judged claim 1 by cascade mechanics rather than by rendering: identical selector specificity (0,1,0) for both `.feed-item` rules, later source position wins, and no `@layer` exists to reorder the cascade.
3. Judged claim 2 as two sub-claims: (a) each stated ratio is arithmetically correct for its hex pair, and (b) the same-colour tokens report the same ratio and are governed by a rule consistent with that ratio. The claim was not read as "these colours are implemented in `style.css`".
4. Used tolerance ±0.02 on ratios, i.e. rounding to two decimals.

## 6 Tests executed

- `grep -n "feed-item\|feed-list{display\|@layer"` on `style.css` — declaration and source-order inventory.
- `sed -n` window reads of `style.css:1031-1071`, `1530-1554`, `1838-1851` to confirm no enclosing `@media` block around the late rules and to see the only `!important` override (`style.css:1850`, print only).
- WCAG 2.x contrast computation, `python` stdlib: sRGB linearisation, relative luminance, `(Lmax+0.05)/(Lmin+0.05)`, for the four requested pairs and seven control pairs.
- `grep -i` for the four light-theme hex values in `style.css` to test whether the proposal is implemented.

No application test suite, build, or lint run was possible: this copy contains no `.venv`, no test files, and no runnable app. Nothing was rendered.

## 7 Actual test results

**Claim 1 — verified.** The editorial layer declares `.feed-item{background:transparent;border:0;border-top:1px solid var(--line);border-radius:0;box-shadow:none;padding:20px 0}` at `style.css:1049-1050`, with `.feed-item:last-child` at `1051`. A later block re-declares the same selector: `.feed-item,.lit-item{position:relative;padding:18px 19px;background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--brand);border-radius:9px;box-shadow:var(--shadow);...}` at `style.css:1550-1552`, plus a hover lift `transform:translateY(-1px)` and `0 6px 18px` shadow at `1553-1554`. Both rules are in the base cascade (the preceding `@media` blocks close before `style.css:1247`), both have specificity 0,1,0, and the later rule wins for `background`, `border`, `border-left`, `border-radius`, `box-shadow` and `padding`. `border:1px solid` also resets the earlier `border-top` shorthand. The de-boxed intent is therefore overridden; `UI_AUDIT.md` §§3, 4.1, P1-12 and its cross-review correction (2026-12-09) are accurate on this point. The only counter-override is `box-shadow:none!important` inside `@media print` at `style.css:1850`, which affects printing only.

**Claim 2 — verified.** Computed against `--paper #F5EFE3` (`DESIGN_SYSTEM.md` §2.1):

| Pair | Claimed | Computed | Delta | Verdict |
|---|---|---|---|---|
| `--ink #1C2A2E` on paper (line "ink on paper") | 12.91 | 12.914 | +0.004 | match |
| `--muted #566565` on paper | 5.32 | 5.323 | +0.003 | match |
| `--copper-ink #8A4528` on paper | 6.19 | 6.190 | 0.000 | match |
| `--focus #A65C3B` on paper | 4.35 | 4.350 | 0.000 | match |

Control pairs in the same table also matched: ink-2 on paper 6.713 vs 6.71; teal on paper 6.519 vs 6.52; copper-ink on copper-soft 5.717 vs 5.72; ink on sheet 13.952 vs 13.95; muted on wash 4.833 vs 4.83; rail ink on tide 11.643 vs 11.64; focus-on-dark on tide 8.323 vs 8.32; `--rule-strong` on paper 3.49 and `--rule` on paper 1.38 as stated.

Internal consistency: `--copper` and `--focus` are the same hex `#A65C3B` and both report 4.35, consistent with the §2.1 rule that copper is never small text on paper (4.35 < 4.5) and with §7 treating the focus ring as non-text needing 3:1, which 4.35 satisfies. `--copper-ink` (6.19) and `--muted` (5.32) clear the 4.5:1 text threshold. No contradiction was found among the four pairs.

One scope note, not a contradiction in the pairs: none of these four hex values occur in `style.css` (`grep -i` returned no matches), so the light-theme pairs describe the Phase 0 proposal, not the shipped palette.

## 8 Limitations

- No browser render or computed-style inspection: verification is source-order and specificity reasoning, not a screenshot or `getComputedStyle` result. The file contains no `@layer`, so the reading is reliable, but it is static analysis.
- Claim 2 was checked for the light theme only, as asked. The dark-theme table was not audited beyond the two control pairs above.
- Only the four named pairs were required; the other ratios were spot checks, not an exhaustive audit of all 20+ tokens, semantic pairs, or the `#FFFFFF`-on-`--teal` button pair.
- Ratio arithmetic assumes the stated hex values are the intended tokens and that the pairs are text-on-background rather than anti-aliased rendering; WCAG ratios cannot certify real rendered contrast on a given display.
- `app.js` was not read, so it is unverified whether inline styles or runtime class toggles further affect `.feed-item`; the audit's claim concerns the cascade in `style.css`, which is what was checked.
- No project test suite, lint, or build exists in this isolated copy, so none was run.

## 9 Dependencies

None. Verification used only the six provided files plus the system `python` stdlib; no network, packages, repository access, or private data.

## 10 Recommended next action

Accept both claims as verified and proceed on the documented basis that `style.css:1049-1050` is dead code until `style.css:1550-1554` is deleted in Phase 1. When the Reading Room tokens land, re-run the same ratio check against the implemented CSS variables and capture at least the 1440/1024/768/360 renders plus one focus-state screenshot, since this review could not confirm rendering.
