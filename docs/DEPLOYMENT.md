# Deployment and operations

## Local Docker release — recommended
The Windows CMD launcher changes to its own directory, checks Docker, generates independent hex secrets if .env is absent, starts Compose with health checks and opens the UI. It is repeatable and does not delete database data. First build needs dependency/image downloads. Docker Desktop + Compose v2/v5 are sufficient; Node and Python are inside the images. Use your existing Docker Desktop installation. Linux/macOS can run `sh start-local.sh` with Docker and Python 3 available; host Ollama routing varies by OS.

Run commands from the new extracted project root:
```powershell
docker compose ps
docker compose logs --tail 100 backend
docker compose logs --tail 100 postgres
docker compose stop
docker compose up -d --build --wait
```
Do not run `docker compose down -v` unless intentionally destroying the new application's database and after taking a verified backup.
Back up database with a binary-safe Docker-side dump. Example (the dump is created inside the container, then copied locally):
```powershell
docker compose exec -T postgres pg_dump -U devopspilot -d devopspilot -Fc -f /tmp/devopspilot.dump
docker compose cp postgres:/tmp/devopspilot.dump ./devopspilot.dump
```
Store this private; never commit it. Restore should be rehearsed to a separate database, not over your only copy.

## Ollama
The local backend container calls http://host.docker.internal:11434 and requests qwen2.5-coder:1.5b. Keep Ollama on your trusted computer. If a different installed model is preferred, change OLLAMA_MODEL in .env and rerun Compose. Do not expose Ollama publicly or disable your firewall. If Docker Desktop cannot connect to Ollama's loopback listener, the native run below bypasses that network boundary. The dashboard reports actual model availability; low RAM may require closing unused software or using rule-only mode.

## Alternative native mode (SQLite quick test, no Docker required)
This is intentionally a separate lightweight developer mode, not your old PostgreSQL database. It helps verify the app and AI directly on Windows. Choose it if Docker is not starting or Ollama is inaccessible from a container.
Open PowerShell in the extracted project root:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:JWT_SECRET = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
$env:LOCAL_DEV = "true"
$env:OLLAMA_URL = "http://127.0.0.1:11434"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Keep this terminal running. If a previous backend is already on port 8000, stop it first; don't terminate an unknown process. Open a second PowerShell from the extracted root:
```powershell
cd frontend
npm ci
npm run dev
```
Open http://localhost:5173. The Vite proxy routes /api to the new backend on port 8000. Native mode creates backend/devopspilot.sqlite3 (ignored by Git); accounts are separate from the Docker/PostgreSQL database. The ephemeral development secret invalidates tokens after restart but not accounts. Swagger UI is at http://127.0.0.1:8000/docs in native mode; it may require network access for its UI assets. Docker mode exposes the API schema at http://localhost:8081/openapi.json and JSON health endpoints, not Swagger UI under the strict CSP.

## Read-only monitoring
Collectors are deliberately outside the backend. This avoids granting broad Docker daemon privileges to a web or AI process. Install the backend requirements once in a local venv and run the host collector with its Python executable from the extracted root:
```powershell
python -m venv .collector-venv
.\.collector-venv\Scripts\python.exe -m pip install -r backend\requirements.txt
docker ps
.\.collector-venv\Scripts\python.exe scripts\collect_docker.py --container YOUR_OWN_CONTAINER --out docker-snapshot.json
```
Inspect the JSON for sensitive data, then sign in as a project admin or DevOps member, open Docker, choose the JSON and save it. Collection is a point-in-time observation, not continuous telemetry.

The GitHub Actions page can fetch real public repositories. For an existing authorized private repository, the host collector reads a restricted token from GITHUB_TOKEN if already configured securely by its authorized operator; do not paste the token into the app or a repo. Use `scripts/collect_github.py --repo OWNER/REPO --out github-snapshot.json` with the collector Python. The collector reads workflow/job/step metadata only. Import the JSON on GitHub Actions; paste inspected raw logs in Log Analyzer when needed.

AWS is optional. An authorized operator with existing AWS access and a reviewed cost policy may run the Boto3 collector for one specified instance. The script does not create resources, modify infrastructure, or request credentials from the application. Use the existing SDK credential chain; no keys in source. Install `scripts/requirements-aws.txt` into the collector environment only when needed. The required IAM read permissions are ec2:DescribeInstances and cloudwatch:GetMetricStatistics scoped according to AWS support. Existing accounts and API calls may incur costs, so keep this disabled unless authorized. See the script's --help for the explicit confirmation argument and import its inspected JSON in AWS monitoring. Without access, use the other modules and label AWS unverified.

## Cloud deployment handoff
The Compose package is suitable for local or private development deployment. Do not expose this release directly to the public Internet. It does not include verified email identity, account reset/revocation, distributed rate limiting, tenant-grade retention, or a complete TLS/security operations setup.

For an authorized infrastructure operator who **already has** a permitted development server and approvals: deploy the extracted source with Docker Compose (the same `compose.yaml`), leave frontend binding on 127.0.0.1, and use an approved private access mechanism. Keep the PostgreSQL service private. Before opening public traffic, configure trusted HTTPS/reverse proxy, restrict network access, implement identity/authorization review and backup/restore, test actual resource costs and obtain security review. This release does not create an EC2 instance, ECR repository, credentials or public DNS. AI on a small cloud instance may not fit memory; use rule-only mode until a suitable approved model host is available.

The optional ECR workflow is manual and only publishes images when an authorized operator has already configured repository variables and OIDC role permissions for existing ECR repositories. No automatic AWS deployment or expenses are triggered by normal pushes. A cloud deployment is conditional and unverified.

## Troubleshooting
| Symptom | Check |
|---|---|
| Docker engine missing | Open Docker Desktop, wait, run docker info |
| Port 8081 unavailable | Set WEB_PORT=8082 in generated .env; rerun launcher |
| Backend unhealthy | docker compose logs --tail 100 backend postgres |
| Database credentials invalid | Preserve .env and volume pair. A changed password won't update an already initialized DB. Do not delete the volume. |
| Local AI unavailable | ollama list, run Ollama normally, model name exact, or use native mode |
| AI slow | Lower model/context, close unnecessary apps, or disable model analysis |
| 401 | Sign in again (2-hour access token) |
| 404 project | Ensure account is assigned to that project |
| GitHub unavailable | Public repo/workflow exists? Rate limit? Use authorized collector if private |
| npm install fails | Check network and Node 24 or supported recent Node; use npm ci |
| Demo snapshot empty | Call the demo /failure endpoint, then collect actual named container |

## Test commands (native environment)
From backend: `python -m pip install -r requirements-dev.txt`, then `python -m pytest -q` (disposable SQLite). From frontend: `npm ci`, `npm run test`, `npm run build`. The CI workflow runs these and exercises PostgreSQL migration with a disposable service. Never point test tools at production data.
