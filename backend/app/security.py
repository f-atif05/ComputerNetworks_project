"""Passwords (bcrypt), JWT (PyJWT, HS256), auth cookie helpers, housekeeping."""
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Response
from sqlalchemy.orm import Session

from app.config import (
    COOKIE_NAME, COOKIE_SECURE, JWT_ALGORITHM, JWT_EXPIRE_MINUTES, JWT_SECRET,
)
from app.models import LoginAttempt, RevokedToken


# ---------- passwords ----------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


# Used to burn the same CPU time when the email does not exist (no timing leak)
DUMMY_HASH = hash_password("not-a-real-password")


# ---------- JWT ----------
def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "jti": uuid.uuid4().hex,  # unique id, used for the logout blacklist
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Verifies signature + expiry. Raises jwt.PyJWTError on any problem."""
    return jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[JWT_ALGORITHM],  # never trust the alg in the token header
        options={"require": ["exp", "iat", "jti", "sub"]},
    )


# ---------- cookie ----------
def set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=JWT_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite="strict"
    )


# ---------- housekeeping ----------
def purge_expired(db: Session) -> None:
    """Delete expired revoked-token rows and old login attempts."""
    now = datetime.now(timezone.utc)
    db.query(RevokedToken).filter(RevokedToken.expires_at < now).delete()
    db.query(LoginAttempt).filter(LoginAttempt.created_at < now - timedelta(days=1)).delete()
    db.commit()