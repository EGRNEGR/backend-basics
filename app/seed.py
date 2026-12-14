"""Учётные записи из задания для локального стенда."""

import asyncio
import secrets

from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.repositories.accounts import seed
from app.services.auth import hash_password


async def main():
    engine = create_async_engine(Settings().database_url)
    try:
        async with engine.begin() as db:
            for name in ("admin", "alice", "bob"):
                hashed = await asyncio.to_thread(
                    hash_password, f"{name}-secret", secrets.token_hex(16)
                )
                await seed(db, name, hashed, name == "admin")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
