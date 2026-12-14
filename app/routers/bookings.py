from typing import Annotated

from fastapi import APIRouter, Query, Response
from pydantic import AwareDatetime

from app.dependencies import CurrentUser, Database, Key, Limit, Offset, Workdays
from app.schemas import Booking, Id, NewBooking, Page, State
from app.services import bookings

router = APIRouter(prefix="/bookings")


@router.post("", status_code=201, response_model=Booking)
async def create(
    db: Database,
    user: CurrentUser,
    calendar: Workdays,
    data: NewBooking,
    key: Key,
    response: Response,
):
    result = await bookings.create(db, calendar, user.id, data, key)
    booking = Booking.model_validate(result)
    response.headers["Location"] = f"/api/v1/bookings/{booking.id}"
    return booking


@router.get("", response_model=Page[Booking])
async def listing(
    db: Database,
    user: CurrentUser,
    resource_id: Id | None = None,
    status: State | None = None,
    since: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    to: AwareDatetime | None = None,
    sort: str = "starts_at",
    limit: Limit = 20,
    offset: Offset = 0,
):
    return await bookings.listing(db, user.id, resource_id, status, since, to, sort, limit, offset)


@router.get("/{booking_id}", response_model=Booking)
async def get(db: Database, user: CurrentUser, booking_id: Id):
    return await bookings.get(db, user.id, booking_id)


@router.post("/{booking_id}/confirm", response_model=Booking)
async def confirm(db: Database, user: CurrentUser, booking_id: Id):
    return await bookings.change(db, user.id, booking_id, "confirmed")


@router.post("/{booking_id}/cancel", response_model=Booking)
async def cancel(db: Database, user: CurrentUser, booking_id: Id):
    return await bookings.change(db, user.id, booking_id, "cancelled")
