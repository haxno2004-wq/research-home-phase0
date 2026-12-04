# Pilot onboarding guide

Status: **draft runbook.** No pilot is scheduled. Use only after the gates in
[`../08_paid_pilot_readiness.md`](../08_paid_pilot_readiness.md) are met and the
agreement/privacy notice are signed.

## 1. Before day one (provider)

- [ ] Free-beta evidence collected; no P1 incident in the final 72 hours.
- [ ] Production restore drill completed from a real archive; counts match.
- [ ] Privacy notice and pilot agreement signed; retention and deletion agreed.
- [ ] Price, invoice details and support window confirmed in writing.
- [ ] `RH_PAID_MODE=1` set; the Portfolio shows the paid-mode ORCID message and
      the import button is disabled.
- [ ] Administrator account created; one test invite redeemed end-to-end.
- [ ] Nightly backup verified; `/healthz` monitored; support contact visible.
- [ ] Demo data cleared or explicitly labelled; no real user data in demos.

## 2. Kickoff (45–60 minutes)

- Introductions, roles, pilot lead and escalation contacts.
- Confirm scope, support hours and feedback cadence.
- Walk through sign-in, password change and invite redemption.
- Agree what success means for this lab: completing the workflow, not a
  publication outcome.

## 3. Core workflow session (60–90 minutes)

1. Create a paper record with title, authors, venue, year and DOI.
2. Verify the DOI and read the source and retrieval date.
3. Get journal recommendations and record why a journal was chosen.
4. Run Literature & Integrity checks against the uploaded library only.
5. Create a submission pack and the authorship/AI-use declaration.
6. Export the data and locate an uploaded document.

## 4. Admin session (30 minutes)

- Invite and revoke users; assign roles; reset temporary passwords.
- Backup and restore orientation: where archives live and how to verify one.
- Incident contact and what to include in a report.
- The data export and deletion request path.

## 5. Weekly check-in (20–30 minutes)

- What worked, what blocked and what was not used.
- One improvement the provider can make within the agreed scope.
- Confirm there is no P1 issue and review the support queue.

## 6. Close-out

- Each participant completes [`FEEDBACK_FORM.md`](FEEDBACK_FORM.md).
- Export each user's data; confirm the retention or deletion choice.
- Write a summary of **real** usage only; never invent usage metrics.
- Decide whether to continue. There is no automatic renewal.

## 7. Support boundaries

- Business hours [timezone], channel [email/chat], response target [hours].
- **P1** means data loss, authentication outage or cross-account exposure;
  acknowledge within [hours] and update at [interval].
- No manuscript editing, journal submission, statistical advice or guaranteed
  acceptance.
