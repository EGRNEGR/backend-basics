from datetime import datetime

import pytest
from sqlalchemy import select

from app.models import Booking, Room
from app.repositories import BookingRepository, RoomRepository
from app.service import book_room


@pytest.mark.integration
def test_booking_saved(db_session):
    room = Room(name="Аудитория 204", capacity=8)
    db_session.add(room)
    db_session.flush()
    start = datetime(2030, 1, 15, 10)
    end = datetime(2030, 1, 15, 11)

    booking = book_room(
        room.id, "Анна", start, end,
        RoomRepository(db_session), BookingRepository(db_session),
    )

    row = db_session.execute(
        select(Booking.room_id, Booking.start_time, Booking.end_time)
        .where(Booking.id == booking.id)
    ).one()
    assert row == (room.id, start, end)
