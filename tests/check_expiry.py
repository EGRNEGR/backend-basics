"""Проверка фоновой отмены из контейнера API без запросов к HTTP."""

import asyncio

import asyncpg

from app.config import Settings


async def check():
    settings = Settings()
    db = await asyncpg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user="booking",
        database="booking",
        password=settings.postgres_password.get_secret_value(),
    )
    room = None
    try:
        room = await db.fetchval(
            "INSERT INTO resources(name, capacity, is_active) VALUES ('Expiry test', 4, false) RETURNING id"
        )
        booking = await db.fetchval(
            """
            INSERT INTO bookings(resource_id, user_id, starts_at, ends_at, calendar_data_stale,
                                  idem_key, created_at)
            SELECT $1, id, now()+interval '1 day', now()+interval '25 hours', false,
                   gen_random_uuid(), now()-interval '16 minutes'
            FROM users WHERE username='alice' RETURNING id
        """,
            room,
        )
        for _ in range(12):
            await asyncio.sleep(1)
            state = await db.fetchval("SELECT status FROM bookings WHERE id=$1", booking)
            if state == "cancelled":
                print("Expired pending booking cancelled without HTTP")
                return
        raise AssertionError(f"Unexpected booking status: {state}")
    finally:
        if room is not None:
            await db.execute("DELETE FROM bookings WHERE resource_id=$1", room)
            await db.execute("DELETE FROM resources WHERE id=$1", room)
        await db.close()


if __name__ == "__main__":
    asyncio.run(check())
