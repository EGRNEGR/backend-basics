"""Репозитории комнаты и бронирования. Уже реализовано, менять не нужно."""

from app.models import Booking, Room


class RoomRepository:
    def __init__(self, session):
        self._session = session

    def get(self, room_id: int) -> Room:
        room = self._session.get(Room, room_id)
        if room is None:
            raise LookupError(f"Комната {room_id} не найдена")
        return room


class BookingRepository:
    def __init__(self, session):
        self._session = session

    def add(self, booking: Booking) -> Booking:
        self._session.add(booking)
        self._session.flush()
        return booking

    def list_for_room(self, room_id: int) -> list[Booking]:
        return (
            self._session.query(Booking)
            .filter(Booking.room_id == room_id)
            .all()
        )
