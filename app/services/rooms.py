from app.errors import DomainError
from app.repositories import bookings, rooms
from app.services.auth import require_admin
from app.services.rules import bounds, gaps


async def find(db, room_id, *, exclusive=False):
    room = await rooms.get(db, room_id, exclusive=exclusive)
    if room is None:
        raise DomainError("NOT_FOUND", "Переговорка не найдена")
    return room


async def get(engine, room_id):
    async with engine.begin() as db:
        return await find(db, room_id)


async def create(engine, user, data):
    require_admin(user)
    async with engine.begin() as db:
        return await rooms.create(db, data)


async def listing(engine, active, kind, limit, offset):
    async with engine.begin() as db:
        return await rooms.listing(db, active, kind, limit, offset)


async def availability(engine, room_id, day):
    start, end = bounds(day)
    async with engine.begin() as db:
        room = await find(db, room_id)
        await bookings.expire(db)
        busy = await bookings.occupied(db, room_id, start, end)
    return {
        "resource_id": room_id,
        "date": day,
        "slots": gaps(start, end, busy) if room["is_active"] else [],
    }


async def equipment(engine, room_id):
    async with engine.begin() as db:
        await find(db, room_id)
        return await rooms.equipment(db, room_id)


async def install(engine, user, room_id, kind):
    require_admin(user)
    async with engine.begin() as db:
        await find(db, room_id, exclusive=True)
        item = await rooms.install(db, room_id, kind)
        if item is None:
            raise DomainError("ALREADY_INSTALLED", "Такое оборудование уже есть в переговорке")
        return item


async def remove(engine, user, room_id, kind):
    require_admin(user)
    async with engine.begin() as db:
        await find(db, room_id, exclusive=True)
        if not await rooms.remove(db, room_id, kind):
            raise DomainError("NOT_FOUND", "Оборудование не найдено")
        await bookings.expire(db)
        if await bookings.room_in_use(db, room_id):
            raise DomainError(
                "EQUIPMENT_IN_USE", "Сначала дождитесь окончания броней или их отмены"
            )
