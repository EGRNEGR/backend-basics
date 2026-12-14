from datetime import UTC, datetime, time, timedelta, timezone

from app.errors import DomainError
from app.schemas import NewBooking, Slot

MSK = timezone(timedelta(hours=3))


def validate(data: NewBooking):
    start = data.starts_at.astimezone(MSK)
    end = data.ends_at.astimezone(MSK)
    if start <= datetime.now(UTC):
        raise DomainError("VALIDATION_ERROR", "Начало должно быть в будущем", "starts_at")
    if start.minute % 15 or start.second or start.microsecond:
        raise DomainError("VALIDATION_ERROR", "Начало должно быть кратно 15 минутам", "starts_at")
    if not timedelta(minutes=15) <= end - start <= timedelta(hours=8):
        raise DomainError(
            "VALIDATION_ERROR", "Допустимая длительность от 15 минут до 8 часов", "ends_at"
        )
    if (end - timedelta(microseconds=1)).date() != start.date():
        raise DomainError(
            "VALIDATION_ERROR", "Выберите время в пределах одних суток по Москве", "ends_at"
        )
    return start.date()


def bounds(day):
    start = datetime.combine(day, time.min, tzinfo=MSK)
    return start, start + timedelta(days=1)


def gaps(start, end, busy):
    slots = []
    cursor = start
    for left, right in busy:
        if left > cursor:
            slots.append(Slot(starts_at=cursor, ends_at=left.astimezone(MSK)))
        cursor = max(cursor, right.astimezone(MSK))
    if cursor < end:
        slots.append(Slot(starts_at=cursor, ends_at=end))
    return slots
