"""Accounts (specification sections 15 to 17): argon2 passwords and short-lived signed tokens.

The tokens are ordinary HS256 JWTs. Only that one algorithm is ever accepted, whatever the
token's header claims.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import User
from app.schemas.errors import AppError, ErrorCode

ACCESS_SECONDS = 15 * 60
REFRESH_SECONDS = 7 * 24 * 60 * 60

_hasher = PasswordHasher()
# Checked when the email is unknown, so both failures take about the same time.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))
# Used only when JWT_SECRET is unset in development: sign-ins then end when the API restarts.
_FALLBACK_SECRET = secrets.token_urlsafe(48)


def _secret() -> bytes:
    settings = get_settings()
    if not settings.jwt_secret and settings.environment == "production":
        raise RuntimeError("JWT_SECRET must be set in production")
    return (settings.jwt_secret or _FALLBACK_SECRET).encode()


def _encode(part: bytes) -> str:
    return base64.urlsafe_b64encode(part).rstrip(b"=").decode()


def _decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def _signature(signed: str) -> str:
    return _encode(hmac.new(_secret(), signed.encode(), hashlib.sha256).digest())


def make_token(user_id: str, kind: str, lifetime: int) -> str:
    header = _encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    claims = {"sub": user_id, "typ": kind, "exp": int(time.time()) + lifetime}
    signed = f"{header}.{_encode(json.dumps(claims).encode())}"
    return f"{signed}.{_signature(signed)}"


def read_token(token: str, kind: str) -> str | None:
    """The user id, or None if the token is forged, expired or of another kind."""
    try:
        header, payload, signature = token.split(".")
        if not hmac.compare_digest(signature.encode(), _signature(f"{header}.{payload}").encode()):
            return None
        claims = json.loads(_decode(payload))
        if claims["typ"] != kind or claims["exp"] <= time.time():
            return None
        return str(claims["sub"])
    except (ValueError, KeyError, TypeError):
        return None


def register(session: Session, email: str, password: str) -> User:
    user = User(email=email, password_hash=_hasher.hash(password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise AppError(
            ErrorCode.INVALID_INPUT, "An account with this email already exists."
        ) from error
    return user


def authenticate(session: Session, email: str, password: str) -> User:
    user = session.scalars(select(User).where(User.email == email)).one_or_none()
    try:
        _hasher.verify(user.password_hash if user else _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        user = None
    if user is None or user.deleted_at:
        raise AppError(ErrorCode.UNAUTHORIZED, "The email or password is not correct.")
    return user
