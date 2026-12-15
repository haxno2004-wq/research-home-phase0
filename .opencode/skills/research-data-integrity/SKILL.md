---
name: Research data integrity
description: Validate academic metadata, identifiers and provenance across Crossref, OpenAlex, DOAJ and ORCID without leaking private research content.
---

# Research data integrity

Use for metadata ingestion, DOI/ORCID checks, deduplication, provenance or source-quality
review.

## Identifier rules

- Normalize DOI by trimming, lowercasing the prefix, and removing only a genuine
  `https://doi.org/` or `doi:` wrapper. Do not rewrite the suffix.
- Validate syntax before a network call. A DOI that looks valid is not thereby verified.
- ORCID iDs are 16 digits with an ISO 7064 MOD 11-2 checksum; reject a bad checksum
  before fetching.
- Send only public identifiers to Crossref/OpenAlex/DOAJ/ORCID. Never send a manuscript,
  extracted text, private note, email or user identity.

## Provenance record

For every imported field retain: provider, query identifier, retrieval timestamp,
source URL/record ID, and whether the field was verified, unavailable or unknown.
Deduplicate on a documented stable key (for example normalized DOI); never merge on
title alone without recording the ambiguity.

## Quality checks

1. Missing fields stay `unknown`/`unavailable`; never fill from memory.
2. A provider error is a failed retrieval, not an empty result.
3. Demo data remains labelled `DEMO DATA — NOT REAL` through every transform.
4. Conflicting providers are surfaced, not silently averaged.
5. Cache hits are labelled as cached; cooldowns are honest.
6. Tests cover malformed identifiers, provider failure, duplicate records and
   private-data non-transmission.

Record exact URLs/identifiers and HTTP outcomes when a live check is in scope. If the
network is unavailable, report not-run and retain the offline validation result.
