from sqlalchemy import text

from app.repositories.pages import page


async def by_key(db, user_id, key):
    result = await db.execute(
        text("SELECT * FROM bookings WHERE user_id=:uid AND idem_key=:key"),
        {"uid": user_id, "key": key},
    )
    return result.mappings().one_or_none()


async def get(db, booking_id, *, lock=False):
    query = "SELECT * FROM bookings WHERE id=:id"
    if lock:
        query += " FOR UPDATE"
    result = await db.execute(text(query), {"id": booking_id})
    return result.mappings().one_or_none()


async def create(db, user_id, data, key, stale):
    result = await db.execute(
        text("""
        INSERT INTO bookings
            (user_id, resource_id, starts_at, ends_at, comment, idem_key, calendar_data_stale)
        VALUES (:uid, :resource_id, :starts_at, :ends_at, :comment, :key, :stale)
        RETURNING *
    """),
        dict(data.model_dump(), uid=user_id, key=key, stale=stale),
    )
    return result.mappings().one()


async def change(db, booking_id, target):
    result = await db.execute(
        text("""
        UPDATE bookings SET status=:target WHERE id=:id RETURNING *
    """),
        {"id": booking_id, "target": target},
    )
    return result.mappings().one()


async def active_count(db, user_id):
    return await db.scalar(
        text("""
        SELECT count(*) FROM bookings WHERE user_id=:uid
            AND status <> 'cancelled' AND ends_at > now()
    """),
        {"uid": user_id},
    )


async def room_in_use(db, room_id):
    return await db.scalar(
        text("""
        SELECT EXISTS (SELECT 1 FROM bookings WHERE resource_id=:room
            AND status <> 'cancelled' AND ends_at > now())
    """),
        {"room": room_id},
    )


async def occupied(db, room_id, start, end):
    result = await db.execute(
        text("""
        SELECT starts_at, ends_at FROM bookings WHERE resource_id=:room
            AND status <> 'cancelled'
            AND tstzrange(starts_at, ends_at, '[)') && tstzrange(:start, :end, '[)')
        ORDER BY starts_at
    """),
        {"room": room_id, "start": start, "end": end},
    )
    return result.all()


async def listing(db, user_id, room_id, state, since, until, sort, limit, offset):
    query = "SELECT * FROM bookings WHERE user_id=:uid"
    params = {"uid": user_id}
    for condition, key, value in [
        ("resource_id=:room", "room", room_id),
        ("status=:state", "state", state),
        ("starts_at>=:since", "since", since),
        ("starts_at<:until", "until", until),
    ]:
        if value is not None:
            query += " AND " + condition
            params[key] = value
    column = {"created_at": "created_at", "starts_at": "starts_at"}[sort.removeprefix("-")]
    direction = "DESC" if sort.startswith("-") else "ASC"
    return await page(db, query, params, f"{column} {direction}, id {direction}", limit, offset)


async def expire(db):
    await db.execute(
        text("""
        UPDATE bookings SET status='cancelled'
        WHERE status='pending' AND created_at <= now() - interval '15 minutes'
    """)
    )
