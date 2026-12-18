"""Общие фикстуры. Уже готовы, использовать как есть, не переписывать."""

import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import Room


class FakeRoomRepository:
    def __init__(self, rooms: dict[int, Room]) -> None:
        self._rooms = rooms

    def get(self, room_id: int) -> Room:
        try:
            return self._rooms[room_id]
        except KeyError as error:
            raise LookupError(f"Комната {room_id} не найдена") from error


class FakeBookingRepository:
    def __init__(self) -> None:
        self.added: list = []

    def add(self, booking):
        booking.id = len(self.added) + 1
        self.added.append(booking)
        return booking

    def list_for_room(self, room_id: int) -> list:
        return [booking for booking in self.added if booking.room_id == room_id]


@pytest.fixture
def room() -> Room:
    return Room(id=1, name="Эверест", capacity=6)


@pytest.fixture
def fake_rooms(room) -> FakeRoomRepository:
    return FakeRoomRepository({room.id: room})


@pytest.fixture
def fake_bookings() -> FakeBookingRepository:
    return FakeBookingRepository()


@pytest.fixture(scope="session")
def engine():
    # Для воркшопа схема создаётся напрямую из моделей, а не через
    # alembic upgrade head, как это сделано в домашнем задании урока 8.
    # Это сознательное упрощение ради времени, обсудим на защите.
    # TEST_DATABASE_URL указывает на ту же базу, что и DATABASE_URL сервиса
    # (см. .env.example), поэтому здесь нет Base.metadata.drop_all(): он
    # снёс бы таблицы и демо-комнату у уже запущенного сервиса api.
    test_engine = create_engine(os.environ["TEST_DATABASE_URL"], future=True)
    Base.metadata.create_all(test_engine)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def db_session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    session_factory = sessionmaker(bind=connection, future=True)
    session = session_factory()
    yield session
    session.close()
    transaction.rollback()
    connection.close()
