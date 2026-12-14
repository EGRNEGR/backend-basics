import asyncio
import logging

from sqlalchemy.exc import SQLAlchemyError

from app.repositories import accounts, bookings


async def run(engine):
    while True:
        try:
            async with engine.begin() as db:
                await bookings.expire(db)
                await accounts.purge_tokens(db)
        except (SQLAlchemyError, OSError):
            logging.getLogger(__name__).exception("Не удалось обработать истёкшие брони и токены")
        await asyncio.sleep(5)
