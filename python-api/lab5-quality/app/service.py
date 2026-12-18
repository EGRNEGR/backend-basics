"""Доменная логика бронирования. Уже реализовано и работает, задача группы её протестировать."""

from datetime import datetime

from app.models import Booking
from app.repositories import BookingRepository, RoomRepository


def _overlaps(start: datetime, end: datetime, other_start: datetime, other_end: datetime) -> bool:
    return start < other_end and other_start < end


def book_room(
    room_id: int,
    organizer: str,
    start: datetime,
    end: datetime,
    rooms: RoomRepository,
    bookings: BookingRepository,
) -> Booking:
    if start >= end:
        raise ValueError("Время начала должно быть раньше времени окончания")

    rooms.get(room_id)  # поднимет LookupError, если комнаты нет

    for existing in bookings.list_for_room(room_id):
        if _overlaps(start, end, existing.start_time, existing.end_time):
            raise ValueError("Комната уже забронирована на этот интервал")

    booking = Booking(room_id=room_id, organizer=organizer, start_time=start, end_time=end)
    return bookings.add(booking)
