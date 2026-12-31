# DevOpsPilot AI
**Local-first software debugging, incident investigation and DevOps monitoring**

A standalone portfolio release based on the FDE project specification. This archive contains editable React and FastAPI source, PostgreSQL schema migrations, tests, deployment configuration and a controlled demonstration. It is independent of your earlier `DevOpsPilot-AI` repository: no existing database, credentials or Git history is overwritten.

## Start on Windows (Docker Desktop)
1. Extract the ZIP into a **new** folder. Keep your original project intact.
2. Start Docker Desktop and wait until its engine is running.
3. Double-click **START_LOCAL.cmd** (or open PowerShell in the extracted folder and run ` .\START_LOCAL.cmd `).
4. The script makes a new private .env containing random credentials, builds the services and waits for their health checks. First run requires Internet access for dependencies and images.
5. Open **http://localhost:8081**. Select **Create account**, register a local account, and make a project.

No cloud account, paid AI API, Docker socket mount, or paid database is required. The package's PostgreSQL is isolated on an internal network and does **not** use your old host port 5433. Stop with **STOP_LOCAL.cmd**; the database volume remains.

If port 8081 is occupied, edit WEB_PORT in the generated .env (for example 8082) and rerun START_LOCAL.cmd. Do not share .env.

## Enable optional real AI
With Ollama already installed on your laptop, run in a separate PowerShell:
```powershell
ollama pull qwen2.5-coder:1.5b
ollama list
```
Start Ollama normally if it is not running. Refresh Overview; the model health card should become healthy if Docker can reach the Windows host. If it cannot, see [Deployment](docs/DEPLOYMENT.md) for a native mode using localhost. Rule-based log and code analysis works without Ollama; no fake model response is generated. The 1.5B model is a reasonable starting candidate for an 8 GB machine, not a performance guarantee.

## Demonstrate the workflow
- Create a project, e.g. Order Management API.
- Open Log analyzer and click Load demo sample. It is explicitly simulated. Analyze and save evidence.
- Open Incidents, enter title/service/severity and choose the stored evidence. Generate a report. Enable local AI if available.
- Approve or reject the suggested manual verification. **No recovery operation is executed.**
- Mark the incident resolved only after your own verification; see Overview and Analytics update.
- For a real controlled failure on your own machine, use the optional demo service (see [Demo guide](docs/DEMO.md)).

## Implemented scope and boundaries

| Module | Functionality in this release |
|---|---|
| Authentication | Argon2id hashes; JWT bearer tokens; register/login; project admin, DevOps and developer roles; activity records |
| Log analysis | Paste/load a text file, severity counts, group repeated patterns, timestamp extraction, rule hints, optional Ollama |
| Debugger | Error/stack trace rule hints and optional local model interpretation |
| Code review | Python AST static heuristics, no execution, optional local model |
| Docker | Explicitly named container collected via host CLI; status, stats and logs as imported snapshots |
| GitHub | Live public workflow and failed job/step metadata; private authorized host collector; raw logs can be pasted manually |
| AWS | Optional Boto3 host collector for an existing authorized EC2 instance and CloudWatch CPU observations; no resources created |
| Incidents | Evidence-linked reports, versions, advisory AI, approval decisions, status/resolution |
| Assistant | Relevant saved project evidence retrieved by keywords; optional Ollama response; per-user chat history |
| Analytics | Real database incident counts, trends, recent evidence, latest snapshot workflow success and container status |
| Deployment | Local Docker Compose, PostgreSQL 17, Nginx, CI workflow and optional ECR publish template for authorized operators |

Cloud provisioning, public production hardening, fully automatic collection, raw GitHub job log downloading, calibrated AI confidence, autonomous recovery, semantic vector search, and enterprise identity are not included. No live AWS or external service has been provisioned. Imported observations are labeled as user-imported, not independently verified.

## Key docs
- [Deployment and troubleshooting](docs/DEPLOYMENT.md)
- [Architecture and schema](docs/ARCHITECTURE.md)
- [Controlled demonstration](docs/DEMO.md)
- [Test record](docs/QA.md)
- [FDE interview guide](docs/INTERVIEW.md)

## Source tree
```
backend/     FastAPI modules, SQLAlchemy models, Alembic migrations, pytest
frontend/    React, Vite, Tailwind, Axios, Recharts, Vitest, Nginx
scripts/     Read-only host collectors and optional browser smoke test
demo/        Controlled sample order service
docs/        Documentation and test evidence
.github/     CI and optional ECR image-publish workflow
compose.yaml Local multi-service deployment
```

Security: run locally, not on the public Internet. Use your own or authorized logs, repositories and resources only. Redaction is best-effort; inspect evidence for secrets before upload and before AI analysis. The app performs no automatic infrastructure actions.
