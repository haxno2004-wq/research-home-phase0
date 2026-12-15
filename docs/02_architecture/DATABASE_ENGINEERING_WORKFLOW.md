# Database Engineering Workflow

**Project:** Research Platform  
**Date:** 2026-12-10  
**Database technology:** SQLite (local development), PostgreSQL (production evaluation)

## 1. Current Database State

The existing application uses SQLite through `research_hub/db.py`. No database file
(`data/research_hub.db`) is currently present in the repository — it is created at
runtime by the application. Migrations and schema management are handled through
`research_hub/db.py`.

## 2. Database Technology Decision

| Factor | SQLite | PostgreSQL |
|---|---|---|
| Local development | Native, no installation | Requires server installation |
| Native DLLs | None (stdlib-safe) | Requires libpq (blocked by Windows App Control) |
| Production use | Suitable for single-user/lower concurrency | Suitable for multi-user production |
| Migration path | Additive via `db.py` | Requires separate migration tooling |

**Decision:** Continue with SQLite for local development. Evaluate PostgreSQL only
when production deployment is justified and approved. Do not introduce unnecessary
database services.

## 3. Schema Design Principles

- Per-user scoping: all research tables must filter by `user_id`
- Additive migrations only; never destructive schema changes
- Primary keys and foreign keys with appropriate constraints
- Indexing strategy for query performance on commonly filtered columns
- Transactions for multi-table write operations
- Audit events table for important actions
- Soft deletes where appropriate (manuscripts, research notes)

## 4. Core Entities (Proposed)

| Entity | Purpose |
|---|---|
| users | Authentication and authorization |
| researcher_profiles | Researcher metadata |
| research_projects | Project containers |
| papers | Discovered literature |
| authors | Paper authors |
| publications | Publication records |
| citations | Citation relationships |
| journals | Journal metadata |
| manuscripts | User manuscripts |
| manuscript_versions | Version history |
| collaborators | Project collaboration |
| permissions | Role-based access control |
| comments | Collaboration comments |
| submission_records | Journal submission tracking |
| publication_records | Publication tracking |
| audit_events | Audit history |
| file_metadata | File storage metadata |

## 5. Migration Strategy

- All schema changes go through `research_hub/db.py`
- Migrations are additive; no dropping of tables or columns
- Schema version tracked in the database
- Migration scripts tested before application

## 6. Backup and Recovery

- Regular backup of `data/research_hub.db`
- Backup tested with restore drill
- Point-in-time recovery considerations for production
- Backup stored separately from live database

## 7. Access Control

- Database-level permissions where supported
- Application-level enforcement of `user_id` scoping
- Role-based access: owner, administrator, editor, commenter, viewer
- First author/admin controls project access

## 8. Data Integrity

- No fabrication of papers, authors, DOIs, citations
- Source provenance tracked for all research metadata
- Deduplication of citation data
- Similarity scores labelled as estimates, not plagiarism verdicts

## 9. Limitations

- No database file currently present; schema inspected through code only
- No live database connection available for testing
- PostgreSQL not installed; cannot test production database behavior
- Windows Application Control blocks native-binary database drivers
