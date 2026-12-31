#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
docker info >/dev/null
if [ ! -f .env ]; then
  umask 077
  printf 'POSTGRES_PASSWORD=%s\nJWT_SECRET=%s\nWEB_PORT=8081\nOLLAMA_URL=http://host.docker.internal:11434\nOLLAMA_MODEL=qwen2.5-coder:1.5b\n' "$(python3 -c 'import secrets;print(secrets.token_hex(32))')" "$(python3 -c 'import secrets;print(secrets.token_hex(32))')" > .env
fi
if grep -q GENERATE_A_RANDOM .env; then echo 'Replace template placeholders securely first.'; exit 1; fi
docker compose up -d --build --wait
echo "Ready on the WEB_PORT configured in .env (default http://localhost:8081)"
