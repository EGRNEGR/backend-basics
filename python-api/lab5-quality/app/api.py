"""HTTP-слой. Уже реализовано, менять не нужно."""

from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories import BookingRepository, RoomRepository
from app.service import book_room

app = FastAPI(title="Room Booking Service")


class BookingCreate(BaseModel):
    room_id: int
    organizer: str
    start_time: datetime
    end_time: datetime


class BookingOut(BaseModel):
    id: int
    room_id: int
    organizer: str
    start_time: datetime
    end_time: datetime


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/bookings", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def post_booking(payload: BookingCreate, session: Session = Depends(get_session)):
    rooms = RoomRepository(session)
    bookings = BookingRepository(session)
    try:
        booking = book_room(
            payload.room_id,
            payload.organizer,
            payload.start_time,
            payload.end_time,
            rooms,
            bookings,
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return booking
