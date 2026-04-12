"""Session auth — httpOnly cookie replaces localStorage key.

Flow:
  POST /auth/login  {api_key} → sets `swarm_session` httpOnly cookie (itsdangerous signed)
  POST /auth/logout               → clears cookie
  Every other endpoint accepts EITHER cookie OR X-API-Key (for CLI/MCP clients)
"""
from __future__ import annotations
import os, secrets, hashlib, hmac as _hmac, time
from fastapi import Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel

COOKIE_NAME = "swarm_session"
COOKIE_TTL = int(os.environ.get("SWARM_SESSION_TTL", "28800"))  # 8h
SESSION_SECRET = os.environ.get("SWARM_SESSION_SECRET", "").encode()

def _sign(payload: str) -> str:
    sig = _hmac.new(SESSION_SECRET, payload.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{payload}.{sig}"

def _verify(token: str) -> str | None:
    if not SESSION_SECRET or not token or "." not in token:
        return None
    payload, sig = token.rsplit(".", 1)
    expected = _hmac.new(SESSION_SECRET, payload.encode(), hashlib.sha256).hexdigest()[:32]
    if not secrets.compare_digest(sig, expected):
        return None
    try:
        kid, issued = payload.split(":", 1)
        if time.time() - int(issued) > COOKIE_TTL:
            return None
        return kid
    except Exception:
        return None


class LoginReq(BaseModel):
    api_key: str


def issue_cookie(response: Response, kid: str) -> None:
    token = _sign(f"{kid}:{int(time.time())}")
    # Default secure=True (HTTPS only). Set SWARM_INSECURE_COOKIE=1 only for local HTTP dev.
    secure = os.environ.get("SWARM_INSECURE_COOKIE") != "1"
    response.set_cookie(
        COOKIE_NAME, token,
        max_age=COOKIE_TTL, httponly=True, secure=secure, samesite="strict", path="/",
    )


def clear_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


async def require_session_or_key(
    request: Request,
    response: Response,
    swarm_session: str | None = Cookie(default=None),
):
    """Accept either a valid session cookie OR X-API-Key header."""
    from security import require_auth  # existing header-based path
    # Try cookie first
    if swarm_session:
        kid = _verify(swarm_session)
        if kid:
            return kid
    # Fall back to API key header
    return await require_auth(request)
