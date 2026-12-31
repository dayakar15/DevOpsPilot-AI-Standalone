# Five-minute FDE demonstration

## 0:00 – 0:40: Problem
Explain: engineers often need to correlate logs, container events, CI workflow failures and cloud metrics. DevOpsPilot records evidence and produces traceable advisory reports instead of pretending to know why everything broke.

## 0:40 – 1:10: Authentication and project
Sign into the local account and select your project. Show backend/database health and optional model availability. Point out that empty metrics are real zero/unknown values, not fabricated numbers.

## 1:10 – 2:10: Controlled incident
From the standalone root with Docker running:
```powershell
docker compose --profile demo up -d demo
docker compose ps demo
```
Open http://localhost:8091/health (200) then http://localhost:8091/failure (intentional 503). This causes a real exception *inside the isolated sample service*. Find its container name using `docker compose ps demo`, then collect the actual Docker snapshot using scripts/collect_docker.py with the name. Import reviewed JSON in Docker. You can alternatively copy the authorized demo log into Log Analyzer. If you use Load demo sample, say explicitly that it is a simulated fixture, not actual telemetry.

## 2:10 – 3:20: Investigation
Analyze and save the log. Create an incident, choose evidence IDs, assign severity, generate a report. Show the evidence references, uncertainty and rule hints. If Ollama is healthy, enable model interpretation and explain that the LLM generates suggestions from bounded evidence, while Python provides deterministic parsing.

## 3:20 – 4:10: Recovery
Approve the suggested manual verification after reviewing it. Clarify that approval is a recorded decision, not an automated command. Verify /health is responding; the /failure endpoint is intentionally programmed to fail and is not a real production incident. Resolve the demonstration incident as an exercise, not as evidence of fixing production.

## 4:10 – 5:00: Analytics and engineering
Refresh Overview and Analytics. Show versioned reports, activity history, automated test output and the separate database service. Explain why local-first makes a zero-additional-cost portfolio possible, why AWS is optional and what remains unverified.

Stop the demo service after use with `docker compose --profile demo stop demo`. This does not remove data.
