# Privacy notice outline — DRAFT, NOT LEGAL ADVICE

Status: **outline for owner/legal review.** It describes what the software
actually stores and transmits; it does not create a legal basis or claim
compliance with any law. Bracketed items are placeholders.

## 1. Who is responsible

- **Provider:** [legal name], [address], privacy contact [email].
- The customer institution may be a controller for its users' data, with the
  provider acting as processor or controller as set out in the pilot agreement.
  The roles must be confirmed before the pilot starts.

## 2. Data collected

- **Account:** username, display name, optional email, affiliation, optional
  ORCID iD, bio, role, invite and timestamps.
- **Research records:** papers, authors, DOI, venue, status, deadlines, notes,
  submission packs, authorship/AI-use declarations and writing-quality reports.
- **Uploaded documents:** only files a user chooses to upload. They stay on the
  hosted instance and are not sent to AI or metadata providers.
- **Security and usage:** session records, activity/audit log, invite records
  and server logs that may include an IP address.
- **Demonstration data:** clearly labelled, isolated and removable; never mixed
  silently with real records.

## 3. Why it is processed

- Provide the invite-only pilot, authenticate users and isolate accounts.
- Verify DOIs and fetch public metadata from Crossref, OpenAlex and DOAJ.
- Generate user-requested reports and keep an audit trail.
- Support, backup, security and incident response.
- **No** advertising, profiling, sale of data, public profiles, follower counts,
  likes or comments.

## 4. Legal bases

- To be confirmed for [jurisdiction]: contract, legitimate interests and consent
  as applicable.
- ORCID import requires explicit consent in the free beta. It is disabled in
  paid mode unless a written ORCID licence is obtained.

## 5. What leaves the instance

- DOI lookups to Crossref and metadata searches to OpenAlex/DOAJ.
- The ORCID iD to the public ORCID API only in the free beta, after consent.
- **No manuscript or uploaded file** is transmitted to these providers.
- No AI provider receives manuscripts by default; AI features are optional and
  bounded.
- Hosting provider [name/region] processes data on the provider's behalf.

## 6. Retention

- Active account and research data: for the pilot and any agreed continuation.
- After termination: **[N] days** for export, then deletion, unless law requires
  longer retention.
- Backups: **[N] days** rotation; deleted data ages out of backups.
- Audit and security logs: **[N] days**.

## 7. Security

- TLS in transit, hashed passwords, server-side account isolation and a
  least-privilege service account.
- Disk encryption if the host provides it; nightly backups with verified
  restores.
- No guarantee of absolute security. Incidents are reported as set out in the
  pilot agreement.

## 8. User rights

- Access, correction, export, deletion and restriction/objection where
  applicable.
- Contact [privacy contact]. Users may complain to [supervisory authority].
- Deletion removes live records; backup copies persist until rotation.

## 9. Cookies

- Strictly necessary session and CSRF cookies only. No analytics, advertising or
  third-party tracking cookies.

## 10. Children

- The service is not intended for children. Pilot users are adults at invited
  institutions.

## 11. Changes and contact

- Material changes are notified to the pilot lead before they take effect.
- Privacy contact: [name, email]. Postal address: [address].
