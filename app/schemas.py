from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, StrictBool, StringConstraints

Id = Annotated[int, Field(gt=0, le=2**63 - 1)]
Kind = Literal["board", "projector", "video"]
State = Literal["pending", "confirmed", "cancelled"]


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[^\x00]+$")
    password: str = Field(min_length=1, max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class User(BaseModel):
    id: int
    is_admin: bool


class NewRoom(BaseModel):
    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=120, pattern=r"^[^\x00]+$"
        ),
    ]
    capacity: int = Field(strict=True, ge=1, le=500)
    is_active: StrictBool = True


class Room(NewRoom):
    id: int
    created_at: datetime


class NewEquipment(BaseModel):
    kind: Kind


class Equipment(NewEquipment):
    resource_id: int


class NewBooking(BaseModel):
    resource_id: Id = Field(strict=True)
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    comment: str | None = Field(default=None, max_length=500, pattern=r"^[^\x00]*$")


class Booking(NewBooking):
    id: int
    user_id: int
    status: State
    created_at: datetime
    calendar_data_stale: bool


class Slot(BaseModel):
    starts_at: datetime
    ends_at: datetime


class Availability(BaseModel):
    resource_id: int
    date: date
    slots: list[Slot]


class Pagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool


class Page[T](BaseModel):
    data: list[T]
    pagination: Pagination
