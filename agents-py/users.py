"""User table + roles. Minimal RBAC built on top of session cookies.

Roles:
  admin   — full access, including destructive ops
  operator — can plan/step/approve, not destroy
  viewer  — read-only

Users are created via env: SWARM_USERS_JSON='[{"email":"a@b","role":"admin","api_key":"..."}]'
Or via CLI: python -m users add <email> <role> <api_key>
"""
from __future__ import annotations
import os, json, hashlib
from sqlmodel import SQLModel, Field, create_engine, Session, select
from typing import Optional

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    role: str = "viewer"       # admin | operator | viewer
    api_key_hash: str          # sha256 of api key
    enabled: bool = True

engine = create_engine("sqlite:///users.db")
SQLModel.metadata.create_all(engine)


def _hash(k: str) -> str:
    return hashlib.sha256(k.encode()).hexdigest()


def seed_from_env():
    raw = os.environ.get("SWARM_USERS_JSON", "")
    if not raw: return
    try:
        users = json.loads(raw)
    except Exception as e:
        print(f"[users] SWARM_USERS_JSON parse fail: {e}"); return
    with Session(engine) as s:
        for u in users:
            h = _hash(u["api_key"])
            existing = s.exec(select(User).where(User.email == u["email"])).first()
            if existing:
                existing.role = u.get("role", existing.role)
                existing.api_key_hash = h
                existing.enabled = u.get("enabled", True)
            else:
                s.add(User(email=u["email"], role=u.get("role", "viewer"),
                           api_key_hash=h, enabled=True))
        s.commit()


def lookup(api_key: str) -> User | None:
    h = _hash(api_key)
    with Session(engine) as s:
        return s.exec(select(User).where(User.api_key_hash == h, User.enabled == True)).first()


ROLE_SCOPES = {
    "admin":    {"plan", "step", "approve", "destroy", "read", "runbook_write"},
    "operator": {"plan", "step", "approve", "read"},
    "viewer":   {"read"},
}


def require_scope(scope: str, role: str) -> bool:
    return scope in ROLE_SCOPES.get(role, set())


seed_from_env()
