@echo off
setlocal
cd /d "%~dp0"
echo DevOpsPilot AI - local installation
docker info >nul 2>&1
if errorlevel 1 (
  echo Docker engine is not ready. Open Docker Desktop and wait, then rerun this file.
  pause
  exit /b 1
)
if not exist ".env" (
  powershell -NoProfile -Command "$p=[guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N'); $s=[guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N'); @(('POSTGRES_PASSWORD='+$p),('JWT_SECRET='+$s),'WEB_PORT=8081','OLLAMA_URL=http://host.docker.internal:11434','OLLAMA_MODEL=qwen2.5-coder:1.5b') | Set-Content -Encoding ASCII .env"
  if errorlevel 1 exit /b 1
)
findstr /C:"GENERATE_A_RANDOM" ".env" >nul
if not errorlevel 1 (
  echo .env contains template placeholders. Rename it then rerun this script to generate credentials.
  pause
  exit /b 1
)
echo Building and starting local containers. First run needs Internet access.
docker compose up -d --build --wait
if errorlevel 1 (
  echo Startup failed. Run docker compose ps and docker compose logs --tail 100.
  pause
  exit /b 1
)
set WEBPORT=8081
for /f "tokens=2 delims==" %%A in ('findstr /B "WEB_PORT=" .env') do set "WEBPORT=%%A"
echo Ready: http://localhost:%WEBPORT%
start "" "http://localhost:%WEBPORT%"
pause
