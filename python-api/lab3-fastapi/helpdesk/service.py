from datetime import datetime, timezone
from functools import lru_cache

from pydantic import BaseModel

from .errors import InvalidStatusTransitionError
from .repository import TicketRepository
from .schemas import (
    ALLOWED_TRANSITIONS,
    Priority,
    Ticket,
    TicketCreate,
    TicketPage,
    TicketStatus,
    TicketUpdate,
)

PRIORITY_RANK = {value: rank for rank, value in enumerate(Priority)}


class Settings(BaseModel):
    default_page_size: int = 5
    max_page_size: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()


class TicketService:
    def __init__(self, repository: TicketRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    def create_ticket(self, payload: TicketCreate) -> Ticket:
        ticket = Ticket(
            **payload.model_dump(),
            id=self._repository.next_id(),
            status=TicketStatus.open,
            created_at=datetime.now(timezone.utc),
        )
        return self._repository.add(ticket)

    def get_ticket(self, ticket_id: int) -> Ticket:
        return self._repository.get(ticket_id)

    def list_tickets(
        self,
        sort_by: str,
        order: str,
        page: int,
        page_size: int | None,
    ) -> TicketPage:
        size = min(
            page_size or self._settings.default_page_size, self._settings.max_page_size
        )
        tickets = self._repository.list_all()
        if sort_by == "priority":
            tickets.sort(
                key=lambda t: PRIORITY_RANK[t.priority], reverse=order == "desc"
            )
        else:
            tickets.sort(key=lambda t: (t.created_at, t.id), reverse=order == "desc")
        start = (page - 1) * size
        return TicketPage(
            items=tickets[start : start + size],
            total=len(tickets),
            page=page,
            page_size=size,
        )

    def update_ticket(self, ticket_id: int, changes: TicketUpdate) -> Ticket:
        ticket = self._repository.get(ticket_id)
        target = changes.status
        if (
            target is not None
            and target != ticket.status
            and target not in ALLOWED_TRANSITIONS[ticket.status]
        ):
            raise InvalidStatusTransitionError(ticket.status, target)

        updated = ticket.model_copy(update=changes.model_dump(exclude_unset=True))
        return self._repository.update(updated)

    def delete_ticket(self, ticket_id: int) -> None:
        self._repository.delete(ticket_id)
