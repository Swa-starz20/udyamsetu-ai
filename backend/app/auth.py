import hmac
import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import settings
from .db import AuthSession, UsageCounter, User, session

router = APIRouter(prefix="/auth")
password_hasher = PasswordHasher()
dummy_hash = password_hasher.hash(secrets.token_urlsafe(32))
COOKIE = "udyam_session"
CSRF = "udyam_csrf"
SESSION_SECONDS = 12 * 3600
Db = Annotated[Session, Depends(session)]


class Login(BaseModel):
    handle: Annotated[str, StringConstraints(min_length=3, max_length=32, pattern=r"^[a-z0-9][a-z0-9_-]+$")]
    password: str = Field(min_length=12, max_length=128)


class Registration(Login):
    access_code: str = Field(max_length=128)
    adult: bool
    synthetic: bool


def digest(value: str) -> str:
    return hmac.digest(settings().session_secret.get_secret_value().encode(), value.encode(), sha256).hex()


def reserve(db: Session, scope: str, window: str, cap: int, tokens: int = 0, token_cap: int = 0) -> bool:
    if cap < 1 or tokens > token_cap:
        return False
    counter = insert(UsageCounter).values(scope=scope, window=window, requests=1, tokens=tokens)
    update = counter.on_conflict_do_update(
        index_elements=[UsageCounter.scope, UsageCounter.window],
        set_={"requests": UsageCounter.requests + 1, "tokens": UsageCounter.tokens + tokens},
        where=(UsageCounter.requests < cap) & (UsageCounter.tokens + tokens <= token_cap),
    ).returning(UsageCounter.requests)
    return db.scalar(update) is not None


def throttle(db: Db, request: Request, handle: str):
    window = str(int(datetime.now(UTC).timestamp()) // 300)
    client = request.client.host if request.client else "local"
    address_allowed = reserve(db, "auth-ip:" + digest(client), window, 25)
    handle_allowed = reserve(db, "auth-user:" + digest(handle), window, 8)
    db.commit()
    if not address_allowed or not handle_allowed:
        raise HTTPException(429, "auth_rate_limit", headers={"Retry-After": "300"})


def identity(user: User) -> dict:
    return {"id": str(user.id), "handle": user.handle, "synthetic": user.demo}


def start_session(db: Db, user: User, request: Request, response: Response):
    previous = request.cookies.get(COOKIE, "")
    if previous:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == digest(previous)))
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    db.add(AuthSession(
        user_id=user.id, token_hash=digest(token), csrf_hash=digest(csrf),
        expires_at=datetime.now(UTC) + timedelta(seconds=SESSION_SECONDS),
    ))
    db.commit()
    options = {"secure": settings().secure_cookie, "samesite": "strict", "max_age": SESSION_SECONDS, "path": "/"}
    response.set_cookie(COOKIE, token, httponly=True, **options)
    response.set_cookie(CSRF, csrf, httponly=False, **options)
    return identity(user)


def authenticated(request: Request, db: Db) -> tuple[User, AuthSession]:
    token = request.cookies.get(COOKIE)
    if not token or len(token) > 128:
        raise HTTPException(401, "sign_in_required")
    row = db.execute(
        select(User, AuthSession).join(AuthSession, AuthSession.user_id == User.id)
        .where(AuthSession.token_hash == digest(token), AuthSession.expires_at > datetime.now(UTC))
    ).one_or_none()
    if row is None:
        raise HTTPException(401, "sign_in_required")
    user, auth = row
    if request.method not in {"HEAD", "GET", "OPTIONS"}:
        csrf = request.headers.get("X-CSRF-Token", "")
        if not csrf or len(csrf) > 128 or not hmac.compare_digest(auth.csrf_hash, digest(csrf)):
            raise HTTPException(403, "security_token_invalid")
    return user, auth


def current_user(auth: Annotated[tuple[User, AuthSession], Depends(authenticated)]) -> User:
    return auth[0]


Principal = Annotated[User, Depends(current_user)]


@router.post("/register", status_code=201)
def register(data: Registration, request: Request, response: Response, db: Db):
    throttle(db, request, data.handle)
    valid_code = hmac.compare_digest(data.access_code.encode(), settings().demo_access_code.get_secret_value().encode())
    if not (valid_code and data.adult and data.synthetic):
        raise HTTPException(403, "registration_unavailable")
    user = User(handle=data.handle, password_hash=password_hasher.hash(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "registration_unavailable") from None
    return start_session(db, user, request, response)


@router.post("/login")
def login(data: Login, request: Request, response: Response, db: Db):
    throttle(db, request, data.handle)
    user = db.scalar(select(User).where(User.handle == data.handle))
    try:
        password_hasher.verify(user.password_hash if user else dummy_hash, data.password)
    except VerificationError:
        raise HTTPException(401, "invalid_credentials") from None
    if not user:
        raise HTTPException(401, "invalid_credentials")
    if password_hasher.check_needs_rehash(user.password_hash):
        user.password_hash = password_hasher.hash(data.password)
    return start_session(db, user, request, response)


@router.get("/me")
def me(user: Principal):
    return identity(user)


@router.post("/logout")
def logout(response: Response, db: Db, auth: Annotated[tuple[User, AuthSession], Depends(authenticated)]):
    db.delete(auth[1])
    db.commit()
    response.delete_cookie(COOKIE, secure=settings().secure_cookie, httponly=True, samesite="strict")
    response.delete_cookie(CSRF, secure=settings().secure_cookie, samesite="strict")
    return {"signed_out": True}
