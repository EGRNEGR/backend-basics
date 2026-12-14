from datetime import date

from fastapi import APIRouter, Response

from app.dependencies import CurrentUser, Database, Limit, Offset
from app.schemas import Availability, Equipment, Id, Kind, NewEquipment, NewRoom, Page, Room
from app.services import rooms

router = APIRouter(prefix="/resources")


@router.post("", status_code=201, response_model=Room)
async def create(db: Database, user: CurrentUser, data: NewRoom, response: Response):
    room = await rooms.create(db, user, data)
    response.headers["Location"] = f"/api/v1/resources/{room['id']}"
    return room


@router.get("", response_model=Page[Room])
async def listing(
    db: Database,
    user: CurrentUser,
    is_active: bool | None = None,
    equipment: Kind | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    return await rooms.listing(db, is_active, equipment, limit, offset)


@router.get("/{resource_id}", response_model=Room)
async def get(db: Database, user: CurrentUser, resource_id: Id):
    return await rooms.get(db, resource_id)


@router.get("/{resource_id}/availability", response_model=Availability)
async def availability(db: Database, user: CurrentUser, resource_id: Id, date: date):
    return await rooms.availability(db, resource_id, date)


@router.get("/{resource_id}/equipment", response_model=list[Equipment])
async def equipment(db: Database, user: CurrentUser, resource_id: Id):
    return await rooms.equipment(db, resource_id)


@router.post("/{resource_id}/equipment", status_code=201, response_model=Equipment)
async def install(db: Database, user: CurrentUser, resource_id: Id, data: NewEquipment):
    return await rooms.install(db, user, resource_id, data.kind)


@router.delete("/{resource_id}/equipment/{kind}", status_code=204)
async def remove(db: Database, user: CurrentUser, resource_id: Id, kind: Kind):
    await rooms.remove(db, user, resource_id, kind)
