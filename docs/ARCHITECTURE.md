# Architecture

## System / data flow
```mermaid
flowchart TD
  U[Engineer] --> N[Nginx: localhost 8081]
  N --> R[React application]
  N -->|REST API / JWT| F[FastAPI]
  F --> DB[(PostgreSQL 17)]
  F --> A[Deterministic parser / Python AST]
  F -->|Bounded sanitized evidence| O[Optional Ollama host]
  F --> G[Public GitHub REST API]
  W[Authorized host collectors] -->|Reviewed JSON snapshot| F
  W --> D[Docker CLI: named container]
  W --> GH[Authorized GitHub API]
  W --> AWS[Existing EC2 / CloudWatch read APIs]
  F --> E[Evidence and report versions]
  E --> U
```
The browser never connects to PostgreSQL, never has database credentials, and cannot run arbitrary commands. Project membership is validated for every project-scoped route. Registration creates a user; creating a project inserts the owner membership in the same transaction. Access is scoped to each project.

## Core schema
```mermaid
erDiagram
 USERS ||--o{ PROJECT_MEMBERS : joins
 PROJECTS ||--o{ PROJECT_MEMBERS : contains
 USERS ||--o{ PROJECTS : owns
 PROJECTS ||--o{ EVIDENCE : collects
 PROJECTS ||--o{ INCIDENTS : tracks
 INCIDENTS ||--o{ INVESTIGATION_REPORTS : versions
 INCIDENTS ||--o{ RECOVERY_ACTIONS : proposes
 PROJECTS ||--o{ CHAT_MESSAGES : stores
 USERS ||--o{ CHAT_MESSAGES : owns
 USERS ||--o{ AUDIT_LOGS : performs
 PROJECTS ||--o{ AUDIT_LOGS : scopes
```
The standalone release uses nine application tables, consolidating the original planned 20 tables into evidence and report records. This is a deliberate redesign, so do not point this release at the earlier project database. IDs are UUID strings, project membership is unique and roles/statuses are constrained. SQLAlchemy JSON fields store sanitized snapshots; incident evidence IDs are validated against the same project in the service. This is application-level integrity, not a normalized junction with database foreign keys. The initial Alembic revision is 0001; PostgreSQL deployment applies it on startup. Native SQLite mode creates schema directly for convenience.

## API routes
Root and health routes are unauthenticated; AI health requires a token. Most endpoints are under /api/v1/projects/{project_id}. The live OpenAPI schema lists request types and all endpoints.
- POST auth/register, auth/login; GET auth/me
- GET/POST projects; GET/POST project members
- GET evidence; POST analyze/logs, analyze/debug, analyze/code
- POST snapshots; POST github (public live)
- GET/POST incidents; PATCH incidents/{id}; GET reports; POST investigate; PATCH actions/{id}
- GET/POST chat; GET analytics; GET activity.

## Design decisions
- Modular monolith: simpler deployment for a student laptop than microservices.
- SQLAlchemy + Alembic: versioned schema, DB portability for tests.
- Argon2id + signed two-hour JWT: no plaintext password storage. Logout clears the client token; server-side revocation is not implemented.
- Local model inference is optional; local rule analysis always works. Model output is untrusted advisory text, not a verified root cause. It has no tools.
- Read-only collection via host scripts; no Docker socket mount or automatic recovery.
- Limited input sizes and in-process throttling; Nginx caps body size. This is not enterprise multi-user protection.
- Incident version generation serialized using row lock on PostgreSQL, with unique version constraint.
- Analytics derived from stored data, no fabricated status or metrics.
- Deployment bind only to localhost, internal PostgreSQL, Nginx security headers and secret .env; distinct database and port from prior project.
