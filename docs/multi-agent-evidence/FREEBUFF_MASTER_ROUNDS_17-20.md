# Additional Freebuff evidence — master rounds 17–20

**Status:** observed, not part of the Phase 0.5 task engine, **not merged into this
branch**. This note records Freebuff work that happened in the sibling
`D:\OPEN\HAXNO_AI_Command_Center` repository while the Phase 0.5 orchestrator was
rate-limited. It is supplementary evidence that Freebuff is a real external CLI agent; it
does not replace the T-104 artifact, contract or review.

## 1. What Freebuff did

The owner handed the HAXNO relay round to Freebuff after opencode hit its daily limit.
Freebuff worked in the main repository and produced three commits on `master`:

| Commit | Author date | Subject | Files |
|---|---|---|---|
| `b09a74d` | 2026-12-09 19:38:48 +0530 | `Handoff: the relay loop registers its own pid` | `AGENTS.md`, `CHANGELOG.md`, `HANDOFF.md`, `docs/10_master_autonomy.md`, `scripts/relay.py`, `scripts/relay_task.ps1`, `tests/test_relay.py` |
| `de71857` | 2026-12-09 19:42:16 +0530 | `Security: review the auth, session and request surface` | `CHANGELOG.md`, `HANDOFF.md`, `docs/SECURITY_REVIEW_AUTH_PASS.md` |
| `82be11c` | 2026-12-09 19:52:51 +0530 | `Handoff: kill a timed-out launcher with its whole tree` | `AGENTS.md`, `CHANGELOG.md`, `HANDOFF.md`, `scripts/relay.py`, `tests/test_relay.py` |

All three commit messages carry the trailer:

```text
🤖 Generated with Codebuff
Co-Authored-By: Codebuff <noreply@codebuff.com>
```

That trailer is Freebuff/Codebuff's own attribution, not an orchestrator claim.

## 2. Verified test result

The orchestrator re-ran the relay tests in the main repository on 2026-12-10:

```text
D:\OPEN\HAXNO_AI_Command_Center> .venv\Scripts\python.exe -m pytest tests/test_relay.py -q
.......................                                                  [100%]
23 passed in 7.98s
```

`HANDOFF.md` also records the full suite at **241 passed, 1 skipped** after round 18 and
**30 relay+handoff tests pass** after round 20. Those full-suite figures are the recorded
claims, not re-run by this worktree; the 23 relay tests above were re-run.

## 3. What the work contained

- `b09a74d`: `relay.py --loop` now writes and clears `.handoff/loop.pid` itself, so a loop
  started by the Startup shortcut is visible to `relay.py status`. The installer adopts
  only a Python image whose command line really runs `relay.py`.
- `de71857`: a static security review of `research_hub/auth.py` and the app middleware.
  It records the controls that hold (scrypt, hashed session tokens, double-submit CSRF,
  no user enumeration, throttling, single-use invites, CSP/HSTS, explicit proxy trust)
  and three findings handed to opencode:
  - F1 — no request-body or password-length cap (availability);
  - F2 — login throttle keyed per identifier+IP only;
  - F3 — `RH_TRUST_PROXY` is load-bearing and silent when missing.
- `82be11c`: a real relay attempt against opencode hung for 240 s; the timeout killed only
  the parent and a child kept the output pipe open. Dispatch now uses `Popen`, kills the
  tree with `taskkill /T /F` on Windows, and reports a timeout instead of wedging the loop.

## 4. Honest limitations

- The work is on `master` at `82be11c`; the `research-home-phase0` worktree is on branch
  `research-home-phase0` at `03287d2` and does **not** contain these commits. Nothing was
  merged or cherry-picked.
- The security review is static only: no live request, no TLS terminator, no deployment.
  Its three findings are **open** and assigned to opencode; they are not fixed here.
- The full-suite totals (241 passed, 1 skipped; 30 relay+handoff tests) are from
  `HANDOFF.md`; only the 23 relay tests were re-run and confirmed.
- This is evidence of one external agent (Freebuff) doing real work, not evidence of a
  multi-agent pool and not a Phase 0.5 task deliverable.

## 5. Provenance

```text
Repository: D:\OPEN\HAXNO_AI_Command_Center
HEAD:       82be11c (master)
Relevant:   b09a74d, de71857, 82be11c
Security doc SHA-256: see FREEBUFF_MASTER_SECURITY_REVIEW.md.sha256
```

The verbatim security review is copied to
`docs/multi-agent-evidence/FREEBUFF_MASTER_SECURITY_REVIEW.md` for convenience; the
authoritative copy is `docs/SECURITY_REVIEW_AUTH_PASS.md` in the main repository at
`82be11c`.
