from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.errors import DomainError, slot_taken
from app.repositories import accounts, bookings
from app.schemas import Booking, NewBooking
from app.services.rooms import find
from app.services.rules import validate


def replay(row, data: NewBooking) -> Booking:
    if any(row[key] != value for key, value in data.model_dump().items()):
        raise DomainError("IDEMPOTENCY_MISMATCH", "Ключ уже использован для другой брони")
    # Все поля, кроме статуса, неизменяемы. В момент создания статус всегда pending.
    return Booking.model_validate(row).model_copy(update={"status": "pending"})


async def create(engine, calendar, user_id: int, data: NewBooking, key: UUID):
    async with engine.connect() as db:
        previous = await bookings.by_key(db, user_id, key)
        if previous:
            return replay(previous, data)
    day = validate(data)
    working, stale = await calendar.workday(day)

    try:
        async with engine.begin() as db:
            await accounts.lock_user(db, user_id)
            # Конкурент мог завершить создание, пока мы ждали календарь или блокировку.
            previous = await bookings.by_key(db, user_id, key)
            if previous:
                return replay(previous, data)
            room = await find(db, data.resource_id)
            if not room["is_active"]:
                raise DomainError("RESOURCE_INACTIVE", "Переговорка недоступна")
            if not working:
                raise DomainError("NON_WORKING_DAY", "Выберите рабочий день", "starts_at")
            await bookings.expire(db)
            validate(data)
            if await bookings.occupied(db, data.resource_id, data.starts_at, data.ends_at):
                raise slot_taken()
            if await bookings.active_count(db, user_id) >= 5:
                raise DomainError("BOOKING_LIMIT_REACHED", "Уже есть пять активных броней")
            return await bookings.create(db, user_id, data, key, stale)
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23P01":
            raise slot_taken() from exc
        raise


async def owned(db, user_id, booking_id, *, lock=False):
    row = await bookings.get(db, booking_id, lock=lock)
    if row is None:
        raise DomainError("NOT_FOUND", "Бронь не найдена")
    if row["user_id"] != user_id:
        raise DomainError("FORBIDDEN", "Операция доступна только владельцу брони")
    return Booking.model_validate(row)


async def get(engine, user_id, booking_id):
    async with engine.begin() as db:
        await bookings.expire(db)
        return await owned(db, user_id, booking_id)


async def change(engine, user_id, booking_id, target):
    async with engine.begin() as db:
        current = await owned(db, user_id, booking_id, lock=True)
        if current.status == "pending" and datetime.now(UTC) >= current.created_at + timedelta(
            minutes=15
        ):
            await bookings.change(db, booking_id, "cancelled")
        elif current.status == "pending" or (
            current.status == "confirmed" and target == "cancelled"
        ):
            return await bookings.change(db, booking_id, target)
    raise DomainError("INVALID_STATE", "Бронь уже подтверждена или отменена")


async def listing(engine, user_id, room_id, state, since, until, sort, limit, offset):
    if sort not in ("starts_at", "-starts_at", "created_at", "-created_at"):
        raise DomainError("INVALID_REQUEST", "Недопустимое поле сортировки", "sort")
    if since and until and since >= until:
        raise DomainError("INVALID_REQUEST", "Верхняя граница должна быть позже нижней", "to")
    async with engine.begin() as db:
        await bookings.expire(db)
        return await bookings.listing(
            db, user_id, room_id, state, since, until, sort, limit, offset
        )
