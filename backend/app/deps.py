"""Shared dependencies: DB session, current user (cookie JWT + revocation), role checks."""
import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import COOKIE_NAME
from app.database import SessionLocal
from app.models import RevokedToken, User
from app.security import decode_token


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """401 = not logged in (missing / invalid / expired / revoked token)."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_token(token)  # signature + expiry
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    if db.get(RevokedToken, payload["jti"]) is not None:
        raise HTTPException(status_code=401, detail="Token has been revoked")

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    request.state.token_payload = payload  # logout / change-password need jti + exp
    return user


def require_roles(*roles: str):
    """403 = logged in but not allowed."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="You do not have permission to do this")
        return user

    return checker