from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncEngine

from app.calendar import Calendar
from app.errors import DomainError, unauthorized
from app.schemas import User
from app.services.auth import authenticate


async def engine(request: Request):
    return request.app.state.engine


async def calendar(request: Request):
    return request.app.state.calendar


Database = Annotated[AsyncEngine, Depends(engine)]
Workdays = Annotated[Calendar, Depends(calendar)]
Limit = Annotated[int, Query(ge=1)]
Offset = Annotated[int, Query(ge=0, le=2**63 - 1)]


async def current_user(
    db: Database,
    bearer: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
):
    if bearer is None:
        raise unauthorized()
    return await authenticate(db, bearer.credentials)


async def idempotency_key(
    idempotency_key: Annotated[UUID | None, Header()] = None,
    x_idempotency_key: Annotated[UUID | None, Header()] = None,
):
    if idempotency_key and x_idempotency_key and idempotency_key != x_idempotency_key:
        raise DomainError("INVALID_REQUEST", "Переданы разные ключи идемпотентности")
    key = idempotency_key or x_idempotency_key
    if key is None:
        raise DomainError("INVALID_REQUEST", "Нужен заголовок Idempotency-Key", "Idempotency-Key")
    return key


CurrentUser = Annotated[User, Depends(current_user)]
Key = Annotated[UUID, Depends(idempotency_key)]
