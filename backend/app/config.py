"""Server-side environment configuration. Never send secrets to clients."""
import os
from pathlib import Path
from dataclasses import dataclass

ROOT = Path(__file__).resolve().parents[1]

@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'devopspilot.sqlite3'}")
    jwt_secret: str = os.getenv("JWT_SECRET", "")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:1.5b")
    github_token: str = os.getenv("GITHUB_TOKEN", "")
    github_repo: str = os.getenv("GITHUB_REPO", "")
    aws_enabled: bool = os.getenv("AWS_MONITORING_ENABLED", "false").lower() == "true"
    aws_region: str = os.getenv("AWS_REGION", "ap-south-1")
    aws_instance_ids: str = os.getenv("AWS_INSTANCE_IDS", "")
    local_dev: bool = os.getenv("LOCAL_DEV", "true").lower() == "true"
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

settings = Settings()
