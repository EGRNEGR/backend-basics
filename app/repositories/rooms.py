from sqlalchemy import text

from app.repositories.pages import page


async def get(db, room_id, *, exclusive=False):
    lock = "FOR UPDATE" if exclusive else "FOR SHARE"
    result = await db.execute(
        text(f"SELECT * FROM resources WHERE id=:room {lock}"), {"room": room_id}
    )
    return result.mappings().one_or_none()


async def create(db, room):
    result = await db.execute(
        text("""
        INSERT INTO resources (name, capacity, is_active) VALUES (:name, :capacity, :is_active)
        RETURNING *
    """),
        room.model_dump(),
    )
    return result.mappings().one()


async def listing(db, active, equipment, limit, offset):
    query = "SELECT * FROM resources r WHERE true"
    params = {}
    if active is not None:
        query += " AND is_active=:active"
        params["active"] = active
    if equipment:
        query += " AND EXISTS (SELECT 1 FROM equipment WHERE resource_id=r.id AND kind=:kind)"
        params["kind"] = equipment
    return await page(db, query, params, "r.id", limit, offset)


async def equipment(db, room_id):
    result = await db.execute(
        text("SELECT * FROM equipment WHERE resource_id=:room ORDER BY kind"), {"room": room_id}
    )
    return result.mappings().all()


async def install(db, room_id, kind):
    result = await db.execute(
        text("""
        INSERT INTO equipment (resource_id, kind) VALUES (:room, :kind)
        ON CONFLICT DO NOTHING RETURNING *
    """),
        {"room": room_id, "kind": kind},
    )
    return result.mappings().one_or_none()


async def remove(db, room_id, kind):
    return await db.scalar(
        text("""
        DELETE FROM equipment WHERE resource_id=:room AND kind=:kind RETURNING kind
    """),
        {"room": room_id, "kind": kind},
    )
