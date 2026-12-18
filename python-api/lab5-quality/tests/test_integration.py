"""Интеграционный тест book_room на реальной базе. Допишите тест по TODO ниже."""

from datetime import datetime

import pytest

from app.models import Room
from app.repositories import BookingRepository, RoomRepository
from app.service import book_room

# TODO: пометьте тест маркером integration (@pytest.mark.integration)

# TODO: добавьте комнату в db_session, вызовите book_room через настоящие
#  RoomRepository и BookingRepository и проверьте, что бронирование
#  реально лежит в таблице bookings с нужными room_id, start_time и end_time
