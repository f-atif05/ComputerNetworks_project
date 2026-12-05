"""Register, login (cookie JWT + throttling), logout (token blacklist), me, change password."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW_MINUTES
from app.deps import client_ip, get_current_user, get_db
from app.models import LoginAttempt, RevokedToken, User
from app.schemas import ChangePasswordIn, LoginIn, RegisterIn, ok, user_view
from app.security import (
    DUMMY_HASH, clear_auth_cookie, create_access_token, hash_password,
    purge_expired, set_auth_cookie, verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])

# Same message for unknown email and wrong password (no account enumeration)
BAD_LOGIN = "Invalid email or password"


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _revoke(db: Session, payload: dict) -> None:
    if db.get(RevokedToken, payload["jti"]) is None:
        db.add(
            RevokedToken(
                jti=payload["jti"],
                expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
            )
        )


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status_code=400, detail="Email is already registered")
    # role is always "user": it is never taken from the client
    user = User(email=body.email, password_hash=hash_password(body.password), role="user")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two simultaneous registrations
        db.rollback()
        raise HTTPException(status_code=400, detail="Email is already registered")
    db.refresh(user)
    return ok(user_view(user), "Account created")


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = client_ip(request)
    now = datetime.now(timezone.utc)
    window = timedelta(minutes=LOGIN_WINDOW_MINUTES)

    # --- throttle: N failures per (email, ip) inside the window -> lockout ---
    failures = (
        db.query(LoginAttempt)
        .filter(
            LoginAttempt.email == body.email,
            LoginAttempt.ip == ip,
            LoginAttempt.success.is_(False),
            LoginAttempt.created_at >= now - window,
        )
        .order_by(LoginAttempt.created_at)
        .all()
    )
    if len(failures) >= LOGIN_MAX_ATTEMPTS:
        unlock_in = max(int((_aware(failures[0].created_at) + window - now).total_seconds()), 1)
        raise HTTPException(
            status_code=429,
            detail=f"Too many failed login attempts. Try again in {-(-unlock_in // 60)} minute(s).",
            headers={"Retry-After": str(unlock_in)},
        )

    user = db.query(User).filter(User.email == body.email).first()
    if user is not None:
        valid = verify_password(body.password, user.password_hash)
    else:
        verify_password(body.password, DUMMY_HASH)  # same timing as a real check
        valid = False

    if not valid:
        db.add(LoginAttempt(email=body.email, ip=ip, success=False))
        db.commit()
        raise HTTPException(status_code=401, detail=BAD_LOGIN)

    # success: forget earlier failures for this (email, ip), log the success
    db.query(LoginAttempt).filter(
        LoginAttempt.email == body.email, LoginAttempt.ip == ip, LoginAttempt.success.is_(False)
    ).delete()
    db.add(LoginAttempt(email=body.email, ip=ip, success=True))
    db.commit()

    set_auth_cookie(response, create_access_token(user.id, user.role))
    return ok(user_view(user), "Logged in")


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _revoke(db, request.state.token_payload)  # blacklist the jti until it would expire anyway
    db.commit()
    purge_expired(db)  # cleanup step: delete expired rows
    clear_auth_cookie(response)
    return ok(None, "Logged out")


@router.get("/me")
def me(user=Depends(get_current_user)):
    return ok(user_view(user))


@router.post("/change-password")
@router.post("/changepassword", include_in_schema=False)  # spelling used in the project plan
def change_password(
    body: ChangePasswordIn,
    request: Request,
    response: Response,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(body.new_password)
    _revoke(db, request.state.token_payload)  # old token dies, a fresh one is issued
    db.commit()
    set_auth_cookie(response, create_access_token(user.id, user.role))
    return ok(None, "Password changed")