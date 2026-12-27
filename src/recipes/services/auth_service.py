"""Password and token policy. Refresh tokens rotate on every use."""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

hasher = PasswordHasher()
DUMMY = hasher.hash(secrets.token_urlsafe(32))


def check_password(stored: str | None, password: str) -> bool:
    try:
        return hasher.verify(stored or DUMMY, password) and stored is not None
    except VerificationError:
        return False


def issue(key: str, uid: str, role: str, sid: str, typ: str, jti: str | None = None) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        dict(
            sub=uid,
            role=role,
            sid=sid,
            typ=typ,
            jti=jti or str(uuid4()),
            iat=now,
            exp=now + (timedelta(minutes=15) if typ == "access" else timedelta(days=7)),
        ),
        key,
        algorithm="HS256",
    )


def decode(key: str, token: str, typ: str) -> dict[str, Any]:
    payload = jwt.decode(
        token,
        key,
        algorithms=["HS256"],
        options={"require": ["exp", "iat", "jti", "typ", "sub", "role", "sid"]},
    )
    if payload["typ"] != typ:
        raise jwt.InvalidTokenError()
    return payload
