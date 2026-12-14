import asyncio
import hashlib
import hmac
import secrets

from app.errors import DomainError, unauthorized
from app.repositories import accounts
from app.schemas import Credentials, Token, User


def hash_password(password: str, salt: str) -> str:
    derived = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    return f"{salt}:{derived.hex()}"


def digest(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


async def issue(engine, data: Credentials) -> Token:
    async with engine.connect() as db:
        row = await accounts.find(db, data.username)
    salt = row["password_hash"].split(":")[0] if row else secrets.token_hex(16)
    candidate = await asyncio.to_thread(hash_password, data.password, salt)
    if not row or not hmac.compare_digest(candidate, row["password_hash"]):
        raise unauthorized()
    token = secrets.token_urlsafe(32)
    async with engine.begin() as db:
        await accounts.save_token(db, row["id"], digest(token))
    return Token(access_token=token)


async def authenticate(engine, token: str) -> User:
    async with engine.connect() as db:
        row = await accounts.by_token(db, digest(token))
    if not row:
        raise unauthorized()
    return User.model_validate(row)


def require_admin(user: User):
    if not user.is_admin:
        raise DomainError("FORBIDDEN", "Операция доступна только администратору")
