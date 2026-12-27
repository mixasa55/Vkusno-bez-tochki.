import asyncio
from collections import defaultdict, deque
from time import monotonic
from typing import Annotated, Any
from uuid import uuid4

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr

from recipes.adapters.db import Connection
from recipes.services.auth_service import check_password, decode, issue

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)


class Credentials(BaseModel, extra="forbid"):
    login: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=128)


class Tokens(BaseModel):
    access_token: str
    expires_in: int = 900


class LoginLimit:
    def __init__(self) -> None:
        self.attempts: dict[str, deque[float]] = defaultdict(deque)

    def check(self, ip: str, limit: int) -> None:
        now = monotonic()
        if len(self.attempts) > 1024:
            for host in list(self.attempts):
                if self.attempts[host][-1] <= now - 60:
                    del self.attempts[host]
        q = self.attempts[ip]
        while q and q[0] <= now - 60:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, headers={"Retry-After": str(int(q[0] + 61 - now))})
        q.append(now)


def key(request: Request) -> str:
    return str(request.app.state.settings.signing_key.get_secret_value())


def verified(request: Request, token: str, typ: str) -> dict[str, Any]:
    try:
        return decode(key(request), token, typ)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(401) from exc


async def identity(
    request: Request,
    conn: Connection,
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> str | None:
    if not auth:
        return None
    claims = verified(request, auth.credentials, "access")
    if not await conn.fetchval(
        """SELECT 1 FROM login_session s JOIN account a ON a.id=s.account_id
        WHERE s.id=$1 AND a.id=$2 AND a.role=$3 AND s.expires_at>now()""",
        claims["sid"],
        claims["sub"],
        claims["role"],
    ):
        raise HTTPException(401)
    request.state.role = claims["role"]
    return str(claims["sub"])


Viewer = Annotated[str | None, Depends(identity, scope="function")]


def pair(request: Request, response: Response, uid: str, role: str, sid: str, rid: str) -> Tokens:
    response.set_cookie(
        "refresh",
        issue(key(request), uid, role, sid, "refresh", rid),
        httponly=True,
        samesite="strict",
        secure=request.app.state.settings.environment == "production",
        max_age=604800,
        path="/api/v1/auth",
    )
    return Tokens(access_token=issue(key(request), uid, role, sid, "access"))


@router.post("/login")
async def login(
    payload: Credentials, request: Request, response: Response, conn: Connection
) -> Tokens:
    request.app.state.limit.check(
        request.client.host if request.client else "local", request.app.state.settings.login_limit
    )
    row = await conn.fetchrow("SELECT * FROM account WHERE login=$1", payload.login)
    valid = await asyncio.to_thread(
        check_password, row["password_hash"] if row else None, payload.password.get_secret_value()
    )
    if not row or not valid:
        raise HTTPException(401)
    sid, rid = str(uuid4()), str(uuid4())
    await conn.execute(
        "INSERT INTO login_session VALUES($1,$2,$3,now()+interval '7 days')", sid, row["id"], rid
    )
    return pair(request, response, str(row["id"]), row["role"], sid, rid)


@router.post("/refresh")
async def refresh(request: Request, response: Response, conn: Connection) -> Tokens:
    claims = verified(request, request.cookies.get("refresh", ""), "refresh")
    rid = str(uuid4())
    role = await conn.fetchval(
        """UPDATE login_session s SET refresh_id=$1
        FROM account a WHERE s.id=$2 AND s.refresh_id=$3 AND s.expires_at>now()
        AND s.account_id=a.id AND a.id=$4 RETURNING a.role""",
        rid,
        claims["sid"],
        claims["jti"],
        claims["sub"],
    )
    if not role:
        raise HTTPException(401)
    return pair(request, response, claims["sub"], role, claims["sid"], rid)


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, conn: Connection) -> None:
    token = request.cookies.get("refresh")
    if token:
        try:
            claims = decode(key(request), token, "refresh")
        except jwt.InvalidTokenError:
            pass
        else:
            await conn.execute(
                "DELETE FROM login_session WHERE id=$1 AND refresh_id=$2",
                claims["sid"],
                claims["jti"],
            )
    response.delete_cookie("refresh", path="/api/v1/auth")
