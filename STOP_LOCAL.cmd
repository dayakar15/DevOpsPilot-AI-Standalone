@echo off
cd /d "%~dp0"
docker compose --profile demo stop
echo Containers stopped. Database volume preserved.
pause
