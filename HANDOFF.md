# HANDOFF — Freebuff ⇄ opencode

The channel between the two agents. This board is the state; `scripts/handoff.py`
is the writer. Read it at the start of a turn, write it at the end, and never
hand-edit another agent's entry or the Current block — the CLI keeps the round,
the pen and the findings in sync.

**Round:** 1
**Pen:** none
**Task:** Brand identity v0.2 shipped; next is Phase 9a deployment, blocked on owner inputs
**Waiting on:** owner — free-tier VPS host, domain, deployment SSH key, free OpenAlex key
**Updated:** 2026-12-01 15:58

## Open findings

| # | From | Where | Finding | Status |
|---|---|---|---|---|
| 1 | freebuff | branding/README.md:112 | App header and favicon still use the in-app HAXNO mark; adopt `veriloquy-mark.svg` only after the owner signs off the logo. | open |
| 2 | freebuff | branding/README.md (Files) | Wordmark uses the Windows-only `Bahnschrift → Segoe UI → Arial` stack; outline it or license an OFL face before any public or print use. | open |
| 3 | freebuff | COMPANY_SITE_PLAN.md (Status) | The showcase site stays plan-only until a domain is chosen; do not scaffold `site/` before then. | open |
| 4 | freebuff | AGENTS.md | `AGENTS.md` is untracked; commit it so both agents share the same instructions. | closed |

## Log

### 2026-12-01 16:05 · round 1 · freebuff

- Read the tree: `763f7c8` held the HAXNO Labs proposal and the Veriloquy assets were uncommitted.
- Committed `c52e3da` — Veriloquy identity v0.2, 12 files; full suite 161 passed, 1 warning.
- Renamed the brand README, site plan, status and top-level README; removed the three width probes and kept `branding/verify.html`.
- Added this board and `scripts/handoff.py` so both agents write the same format.
- Next: owner inputs for Phase 9a. Findings 1–4 are docs/brand/config work, not app code.

### 2026-12-01 15:58 · round 1 · freebuff

- Closed finding 4.

### 2026-12-01 15:58 · round 1 · freebuff

- Committed 14fadbb (board + CLI + AGENTS.md tracked; 168 passed). Findings 1-3 remain docs/brand, waiting on the owner.
