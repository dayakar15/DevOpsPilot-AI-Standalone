import re
import secrets
import time
from collections import defaultdict, deque
from threading import Lock
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .models import User, Member

if settings.jwt_secret and len(settings.jwt_secret) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")
if not settings.jwt_secret and not settings.local_dev:
    raise RuntimeError("JWT_SECRET is required outside local development")
SECRET = settings.jwt_secret or secrets.token_urlsafe(48)
hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
bearer = HTTPBearer(auto_error=False)
limits = defaultdict(deque)
lock = Lock()

def throttle(request: Request, scope: str, count: int = 20, window: int = 60):
    # In-process, single-worker rate limiter. Set bounded key space.
    key = (request.client.host if request.client else "unknown", scope)
    t = time.monotonic()
    with lock:
        if len(limits) > 4096:
            for k in list(limits):
                if not limits[k] or limits[k][-1] < t-600: del limits[k]
            if len(limits) > 4096 and key not in limits:
                raise HTTPException(429, "Too many requests")
        q = limits[key]
        while q and q[0] < t-window: q.popleft()
        if len(q) >= count: raise HTTPException(429, "Try again later")
        q.append(t)

def normalize_email(email: str):
    value = email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise HTTPException(422, "Enter a valid email address")
    return value

def verify_password(password, password_hash):
    try: return hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError): return False

def token(user):
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user.id, "iat": now, "exp": now+timedelta(hours=2), "iss":"devopspilot"}, SECRET, algorithm="HS256")

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    try:
        if not credentials: raise ValueError()
        claims = jwt.decode(credentials.credentials, SECRET, algorithms=["HS256"], issuer="devopspilot", options={"require":["exp","sub","iss"]})
        u = db.get(User, claims["sub"])
        if not u: raise ValueError()
        return u
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(401, "Sign in to continue", headers={"WWW-Authenticate":"Bearer"})

def require_project(db, user, project_id, roles=None):
    from sqlalchemy import select
    m = db.scalar(select(Member).where(Member.project_id==project_id, Member.user_id==user.id))
    if not m: raise HTTPException(404, "Project not found")
    if roles and m.role not in roles: raise HTTPException(403, "Insufficient project permission")
    return m
