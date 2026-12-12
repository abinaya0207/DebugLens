import hashlib
import hmac
import secrets
import time
from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError

from .db import Usage, User, session, settings, utcnow
from .schemas import Credentials, Preferences, Profile, Session

router = APIRouter()
hashes = PasswordHasher(memory_cost=32768, time_cost=3, parallelism=1)
dummy = hashes.hash(secrets.token_hex())
bearer = HTTPBearer(auto_error=False)


def limit(db, identity, cap):
    hour = int(time.time() // 3600)
    key = hmac.new(
        settings.jwt_secret.encode(), f"{identity}/{hour}".encode(), hashlib.sha256
    ).hexdigest()
    insert = sqlite_insert if db.bind.dialect.name == "sqlite" else postgres_insert
    stmt = insert(Usage).values(key=key, hour=hour, count=1)
    count = db.scalar(
        stmt.on_conflict_do_update(
            index_elements=[Usage.key], set_={"count": Usage.count + 1}
        ).returning(Usage.count)
    )
    if count == 1:
        db.execute(delete(Usage).where(Usage.hour < hour - 1))
    db.commit()
    if count > cap:
        raise HTTPException(429, "Hourly limit reached. Try again next hour.")


def optional(req: Request, credentials=Depends(bearer), db=Depends(session)):
    if not req.headers.get("authorization"):
        return None
    try:
        claims = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "sid"]},
        )
        user = db.get(User, int(claims["sub"]))
        if user and secrets.compare_digest(user.version, claims["sid"]):
            return user
    except (jwt.InvalidTokenError, AttributeError, ValueError, TypeError):
        pass
    raise HTTPException(401, "Session expired. Sign in again.")


def required(u=Depends(optional)):
    if not u:
        raise HTTPException(401, "Sign in first.")
    return u


def issue(u):
    token = jwt.encode(
        {"sub": str(u.id), "sid": u.version, "exp": utcnow() + timedelta(hours=1)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    return Session(token=token, email=u.email, preferences=u.preferences)


@router.post("/register", status_code=201)
def register(body: Credentials, req: Request, db=Depends(session)) -> Session:
    limit(db, "auth:" + req.client.host, 20)
    if (
        not body.password.strip()
        or body.password.lower() == body.email.lower()
        or len(set(body.password)) < 5
    ):
        raise HTTPException(422, "Choose a less predictable passphrase.")
    u = User(email=body.email.lower(), password=hashes.hash(body.password))
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Unable to register this email.")
    return issue(u)


@router.post("/login")
def login(body: Credentials, req: Request, db=Depends(session)) -> Session:
    limit(db, "auth:" + req.client.host, 20)
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    try:
        hashes.verify(u.password if u else dummy, body.password)
    except VerificationError:
        raise HTTPException(401, "Invalid email or password.")
    if not u:
        raise HTTPException(401, "Invalid email or password.")
    return issue(u)


@router.post("/logout", status_code=204)
def logout(u=Depends(required), db=Depends(session)):
    u.version = secrets.token_hex(16)
    db.commit()


@router.get("/me")
def profile(u=Depends(required)) -> Profile:
    return Profile(email=u.email, preferences=u.preferences)


@router.put("/me/preferences")
def preferences(
    body: Preferences, u=Depends(required), db=Depends(session)
) -> Preferences:
    u.preferences = body.model_dump()
    db.commit()
    return body


@router.delete("/me", status_code=204)
def delete_me(u=Depends(required), db=Depends(session)):
    db.delete(u)
    db.commit()
