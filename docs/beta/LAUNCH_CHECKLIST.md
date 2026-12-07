# Beta launch and rollback checklist — zero spend

Status: **draft.** Nothing is deployed. Every box must be checked on the real
host; a local pass does not count as a production pass. Commands live in
[`../deploy/README.md`](../deploy/README.md).

## A. Pre-launch (blocking)

### Host and access

- [ ] Free-tier VPS or temporary Cloudflare Tunnel chosen; no paid fallback.
- [ ] Non-root `haxno` service user; SSH keys only; root/password login disabled.
- [ ] Firewall allows 22/80/443 only; `8001`, `8000` and `8501` are not public.
- [ ] App binds `127.0.0.1:8001`; Caddy is the only public listener.
- [ ] TLS certificate issued; HTTP redirects to HTTPS; HSTS present.
- [ ] `.env` is `600`, owned by `haxno`, outside git; `RH_PAID_MODE=0` for the
      free beta.
- [ ] Free `OPENALEX_API_KEY` added before more than five active testers; the key
      is not committed.

### App and accounts

- [ ] First administrator created through an SSH tunnel **before** exposure.
- [ ] One test invite created, redeemed and then kept as a documented test
      account or deleted.
- [ ] Login throttling, CSRF, and the Secure/HttpOnly/SameSite session cookie
      verified.
- [ ] Cross-user isolation spot-check: a second account cannot read the first
      account's papers or documents.
- [ ] Demo data cleared or labelled; no real user data in demo records.
- [ ] ORCID import works only after explicit consent; the free beta keeps
      `RH_PAID_MODE=0`.

### Data and operations

- [ ] Nightly backup timer installed and one archive verified.
- [ ] **Production restore drill:** restore a real archive into a throwaway
      directory; `quick_check` is `ok`; counts and SHA-256 match the live data.
- [ ] Exactly one scheduler (Sentinel timer or Ops loop), not both.
- [ ] `/healthz` monitored; a free alert channel is tested or a daily manual
      check is named.
- [ ] Log rotation active; free disk is above the Sentinel threshold.
- [ ] Support contact visible; incident steps written.

### Content and legal

- [ ] Privacy notice and beta terms reviewed by the owner/legal before inviting.
- [ ] Tester guide, invite message and known-limits list match the running build.
- [ ] One invite code per tester; expiry recorded.
- [ ] No public profiles, follower counts, likes, comments or posting.

### UI

- [ ] Clean-browser smoke at **360 / 768 / 1024 / 1440 px**, light and dark.
- [ ] No console errors; no page-level horizontal overflow; keyboard focus is
      visible.
- [ ] Paid-mode state checked on a throwaway instance: `RH_PAID_MODE=0` shows the
      import button; `RH_PAID_MODE=1` shows the honest message, disables the
      button and the API returns 403.

## B. Launch day

- [ ] Record the deployed commit and tag it.
- [ ] Take a pre-launch backup and verify it.
- [ ] Invite the first **3 testers only**; keep the rest for the next day.
- [ ] Watch logs, `/healthz` and the first sign-ins for 60 minutes.
- [ ] Ask each tester to complete the 10-minute workflow and send feedback.

## C. First 72 hours

- [ ] No P1 (data loss, auth bypass, cross-user leak, outage) open.
- [ ] Backups verified on three consecutive days.
- [ ] Fix blockers before adding testers; do not add features.
- [ ] Record real feedback only; no invented metrics or testimonials.
- [ ] Beta gate met: at least three researchers complete sign-in → paper →
      DOI verify → journal recommendation → integrity → submission pack →
      export.

## D. Rollback

Trigger: a P1 that cannot be fixed forward within 30 minutes, a failed
migration, or corrupt data.

1. **Stop writes:** put up a maintenance page or stop the service.
2. **Preserve evidence:** copy logs, the current database and the failed archive
   aside. Do not overwrite them.
3. **Verify the target:** restore the last verified archive into a throwaway
   directory; run `quick_check`; compare counts and SHA-256 with the manifest.
4. **Restore live only after the check passes:** set ownership and permissions
   back to `haxno`.
5. **Restart and smoke:** `/healthz`, sign-in, read one paper, upload one test
   file (then delete it).
6. **Tell testers:** what happened, what was restored and what data, if any, was
   lost.
7. **Record and fix:** write the incident and exact commands; fix the cause
   before re-opening.

Do **not** "roll back" by deleting the database or by restoring an unverified
archive. A backup that has never been restored is not a proven backup.

## E. Local rollback rehearsal (zero spend)

Rehearse on a **copy** before the host exists:

- [x] Copy the live database to a temp directory; never modify the live file.
- [x] Take archive A.
- [x] Change one record in the temp copy; take archive B.
- [x] Restore archive A into a throwaway directory; `quick_check` is `ok`.
- [x] Confirm the record matches the archive-A state and counts match.
- [x] Record the result in `deploy/README.md`.
- [ ] Repeat on the production host with a real archive after deployment.

**Local result 2026-12-04:** rollback rehearsal passed. Archive A was restored
after a later change; the changed record reverted to its archive-A value,
`quick_check` was `ok`, and the paper/user counts matched. This proves the
archive/restore path, not a production rollback.
