"""Pieces shared by the route files: database session, current user, rate limits."""
import hashlib
import time

from fastapi import Cookie, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LoginSession, User


def get_db(request: Request):
    db = request.app.state.session_factory()
    try:
        yield db
    finally:
        db.close()


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(session: str | None = Cookie(default=None), db: Session = Depends(get_db)) -> User:
    row = db.execute(
        select(User)
        .join(LoginSession, LoginSession.user_id == User.id)
        .where(LoginSession.token_hash == token_hash(session or ""), LoginSession.expires_at > time.time())
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(401, "Log in to continue")
    return row


def client_ip(request: Request) -> str:
    if request.app.state.settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def limit_auth(request: Request):
    if not request.app.state.auth_limiter.allow(client_ip(request)):
        raise HTTPException(429, "Too many attempts. Wait a minute and try again")
