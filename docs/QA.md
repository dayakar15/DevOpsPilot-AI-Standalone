# Verification record

The standalone source was checked in a Linux development workspace before packaging. These are observed results, not claims about a Windows or cloud deployment.

| Check | Observed result |
|---|---|
| FastAPI / SQLAlchemy tests | 11 passed; 1 optional live PostgreSQL test skipped |
| SQLite migration | Upgrade to head and schema consistency check passed |
| PostgreSQL offline migration | SQL generation passed |
| React production build | Passed; Vite reports a large bundle advisory |
| Vitest | 3 passed |
| Chromium browser smoke test | Registration, project creation, sample analysis, incident report, approval, resolution, dashboard, analytics and sign-out passed against the real API with SQLite |

The browser smoke uses simulated diagnostic input and no external AI service. Tests cover unavailable/simulated model responses and GitHub fixtures, not real remote services. The workspace had no usable Docker engine or live PostgreSQL. The Docker image build, Compose runtime, Windows batch launchers, live PostgreSQL, actual Ollama inference, real GitHub/AWS calls, and GitHub Actions/ECR have not been verified here. No cloud resources were provisioned. Test dependencies emitted deprecation warnings; the production frontend build emitted a bundle-size warning. Run the included CI or local tests to confirm your environment.

## Reproduce
Native backend setup and migration commands are in DEPLOYMENT.md. Run `python -m pytest -q` from backend and `npm test` / `npm run build` from frontend. The optional scripts/browser_smoke.py requires Playwright and a Chromium browser (see its header). Compose startup includes health checks.
