# Database Architecture Proposal

**Project:** Research Platform  
**Date:** 2026-12-10  
**Status:** PROPOSAL (not implemented)

## 1. Entity Relationship Overview

```
users (1) ──< research_projects (1) ──< manuscripts (1) ──< manuscript_versions
  │                                          │
  │                                          └──< collaborators
  │                                          └──< comments
  │                                          └──< submission_records
  │
  └──< researcher_profiles
  └──< permissions

research_projects (1) ──< papers (many-to-many via citations)
papers ──< authors
papers ──< publications
papers ──< citations
journals (1) ──< publications
```

## 2. Core Tables

| Table | Primary Key | Key Columns |
|---|---|---|
| users | user_id | email, password_hash, role, created_at |
| researcher_profiles | profile_id | user_id, institution, orcid, bio |
| research_projects | project_id | user_id, name, description, created_at, updated_at |
| papers | paper_id | doi, title, abstract, source, retrieved_at |
| authors | author_id | paper_id, name, orcid, affiliation |
| publications | publication_id | user_id, journal_id, paper_id, status, submitted_at |
| journals | journal_id | issn, name, publisher, scope |
| citations | citation_id | citing_paper_id, cited_paper_id |
| manuscripts | manuscript_id | user_id, project_id, title, status, created_at |
| manuscript_versions | version_id | manuscript_id, version_number, content, created_at |
| collaborators | collab_id | project_id, user_id, role, invited_by |
| permissions | permission_id | project_id, user_id, role |
| comments | comment_id | manuscript_id, user_id, content, created_at |
| submission_records | submission_id | manuscript_id, journal_id, status, submitted_at |
| publication_records | record_id | manuscript_id, journal_id, doi, published_at |
| audit_events | event_id | user_id, action, target_type, target_id, timestamp |
| file_metadata | file_id | user_id, filename, file_type, file_size, storage_path |

## 3. Relationships

| Relationship | Type | Constraint |
|---|---|---|
| user → projects | 1:N | ON DELETE CASCADE (user's projects removed) |
| project → manuscripts | 1:N | ON DELETE CASCADE |
| manuscript → versions | 1:N | ON DELETE CASCADE |
| manuscript → collaborators | 1:N | ON DELETE CASCADE |
| user → collaborators | M:N | Unique (project_id, user_id) |
| paper → authors | 1:N | ON DELETE CASCADE |
| paper → citations | M:N | Self-referential |
| journal → publications | 1:N | ON DELETE SET NULL |

## 4. Indexing Strategy

- `users.email` — unique, for login lookup
- `research_projects.user_id` — for per-user scoping
- `manuscripts.user_id` — for per-user scoping
- `papers.doi` — unique, for dedup
- `citations.citing_paper_id` and `citations.cited_paper_id` — for citation traversal
- `audit_events.user_id` and `audit_events.timestamp` — for audit queries

## 5. Transactions

- Multi-table writes (manuscript + version + audit event) in a single transaction
- Submissions recorded atomically with manuscript status change
- Collaborator invitations with permission creation in one transaction

## 6. Migration Strategy

- All migrations through `research_hub/db.py`
- Additive only; no destructive changes
- Schema version tracked
- Backward-compatible changes only

## 7. Access Control

- Per-user scoping enforced at application layer via `user_id`
- Role-based permissions: owner, administrator, editor, commenter, viewer
- First author is default owner/admin
- Authorship and editing rights separate

## 8. Data Integrity Rules

- No fabricated papers, authors, DOIs, citations
- Source provenance for all external metadata (Crossref, OpenAlex)
- Deduplication of citation data
- Similarity scores as estimates only
- Demo data flagged `DEMO DATA — NOT REAL`

## 9. Limitations

- SQLite only for local development; PostgreSQL not evaluated
- No live database available for schema validation
- Windows Application Control blocks native-binary database drivers
