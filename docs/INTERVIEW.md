# FDE interview brief

**Resume entry:** DevOpsPilot AI — local-first incident investigation platform. Built a React/FastAPI application with JWT authentication, project-specific authorization, SQLAlchemy/PostgreSQL schema migrations, deterministic log analysis, static Python analysis, evidence-linked incident reports and optional Ollama inference. Designed read-only infrastructure evidence collection and a Docker Compose deployment; external integration and cloud validation are conditional. Only claim what you have personally run and verified.

## Forty concise technical questions

1. **Customer problem?** Fragmented evidence makes incident diagnosis slow.
2. **Target user?** Developers, DevOps engineers and reliability teams.
3. **MVP?** Collect a log, analyze, investigate, record a decision.
4. **Why modular monolith?** Clear modules without distributed deployment overhead.
5. **Why React?** Reusable views and client state.
6. **Why REST?** Uniform HTTP interface between UI and backend.
7. **Why FastAPI?** Python-oriented APIs with validation and schema.
8. **Why PostgreSQL?** Relational integrity and structured flexible payloads.
9. **Why SQLAlchemy?** Model-based query abstraction.
10. **Why migrations?** Repeatable schema changes.
11. **What is a primary key?** Unique row identifier.
12. **What is a foreign key?** Enforced reference to an existing row.
13. **Why UUID strings?** Unique identifiers across contexts and portable tests.
14. **Why project members?** Many-to-many identity and authorization.
15. **Why hash passwords?** Avoid reversible password storage.
16. **Why Argon2id?** Memory-hard password hashing.
17. **What is JWT?** Signed token carrying claims and expiry.
18. **Authentication vs authorization?** Identity vs permission.
19. **How prevent IDOR?** Verify membership per project and resource scope.
20. **How handle duplicate accounts?** Unique normalized email and constraint handling.
21. **Why parse logs deterministically?** Accurate counts independent of LLM guessing.
22. **How group errors?** Normalize numeric fragments and group messages.
23. **What is an AST?** Structured representation of Python syntax.
24. **Why not execute code?** Prevent arbitrary behavior from submitted input.
25. **What is Ollama?** Local model inference runtime.
26. **Why small model?** Lower memory requirements for an 8 GB laptop.
27. **What if AI unavailable?** Report unavailable, retain deterministic findings.
28. **Why no automatic recovery?** Avoid disruptive actions based on uncertain output.
29. **What is prompt injection?** Untrusted evidence may attempt to manipulate model behavior.
30. **Mitigation?** Bound and redact evidence, separate instructions, no tool access.
31. **Why retain evidence?** Traceability and reproducibility.
32. **Why version reports?** Preserve prior interpretations.
33. **How get Docker data?** Read-only host collector for a named container.
34. **Why not mount Docker socket?** Broad daemon permissions create major risk.
35. **How monitor GitHub?** Read REST workflow and job metadata.
36. **How monitor AWS?** Optional authorized Boto3 collector; no provisioning.
37. **What is MTTR?** Here, average incident creation-to-resolution time in minutes.
38. **What is CI?** Automatically run tests and builds on changes.
39. **What is a Docker volume?** Persistent storage outside container lifetime.
40. **What remains before production?** Live integration/load testing, identity, revocation, retention, TLS, backups and security review.
