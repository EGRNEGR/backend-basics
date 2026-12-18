from datetime import datetime

import pytest

from app.service import book_room

pytestmark = pytest.mark.unit


def at(hour, minute=0):
    return datetime(2030, 1, 15, hour, minute)


def test_booking_added(room, fake_rooms, fake_bookings):
    booking = book_room(room.id, "Анна", at(10), at(11), fake_rooms, fake_bookings)

    assert fake_bookings.added == [booking]
    assert booking.room_id == room.id
    assert booking.organizer == "Анна"
    assert (booking.start_time, booking.end_time) == (at(10), at(11))


def test_unknown_room(fake_rooms, fake_bookings):
    before = fake_bookings.added.copy()
    with pytest.raises(LookupError):
        book_room(404, "Анна", at(10), at(11), fake_rooms, fake_bookings)
    assert fake_bookings.added == before


@pytest.mark.parametrize("end", [at(10), at(9)], ids=["empty", "reversed"])
def test_invalid_interval(end, room, fake_rooms, fake_bookings):
    before = fake_bookings.added.copy()
    with pytest.raises(ValueError):
        book_room(room.id, "Анна", at(10), end, fake_rooms, fake_bookings)
    assert fake_bookings.added == before


@pytest.mark.parametrize(
    "start, end, overlaps",
    [
        (at(9), at(10), False),
        (at(11), at(12), False),
        (at(9, 30), at(10, 30), True),
        (at(10, 30), at(11, 30), True),
        (at(10), at(11), True),
        (at(9), at(12), True),
        (at(10, 15), at(10, 45), True),
        (at(9), at(10, 1), True),
        (at(10, 59), at(12), True),
    ],
)
def test_overlap(start, end, overlaps, room, fake_rooms, fake_bookings):
    book_room(room.id, "Анна", at(10), at(11), fake_rooms, fake_bookings)
    before = fake_bookings.added.copy()

    if overlaps:
        with pytest.raises(ValueError, match="уже забронирована"):
            book_room(room.id, "Борис", start, end, fake_rooms, fake_bookings)
        assert fake_bookings.added == before
    else:
        booking = book_room(room.id, "Борис", start, end, fake_rooms, fake_bookings)
        assert fake_bookings.added == [*before, booking]
