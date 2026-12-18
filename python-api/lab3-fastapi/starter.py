from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse

from helpdesk.errors import InvalidStatusTransitionError, TicketNotFoundError
from helpdesk.repository import TicketRepository
from helpdesk.schemas import Ticket, TicketCreate, TicketPage, TicketUpdate
from helpdesk.service import Settings, TicketService, get_settings

_repository = TicketRepository()


def get_repository() -> TicketRepository:
    return _repository


def get_service(
    repository: Annotated[TicketRepository, Depends(get_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TicketService:
    return TicketService(repository, settings)


Service = Annotated[TicketService, Depends(get_service)]

app = FastAPI(title="HelpDesk Lite")


@app.exception_handler(TicketNotFoundError)
def handle_not_found(request: Request, exc: TicketNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)}
    )


@app.exception_handler(InvalidStatusTransitionError)
def handle_invalid_transition(
    request: Request, exc: InvalidStatusTransitionError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)}
    )


@app.post(
    "/tickets",
    response_model=Ticket,
    status_code=status.HTTP_201_CREATED,
    tags=["tickets"],
    summary="Создать тикет",
)
async def create_ticket(payload: TicketCreate, service: Service):
    return service.create_ticket(payload)


@app.get(
    "/tickets",
    response_model=TicketPage,
    tags=["tickets"],
    summary="Получить список тикетов",
)
async def list_tickets(
    service: Service,
    sort_by: str = Query("created_at", pattern="^(created_at|priority)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    page_size: int | None = Query(None, ge=1),
):
    return service.list_tickets(sort_by, order, page, page_size)


@app.get(
    "/tickets/{ticket_id}",
    response_model=Ticket,
    tags=["tickets"],
    summary="Получить тикет по id",
    responses={404: {"description": "Тикет не найден"}},
)
async def get_ticket(ticket_id: int, service: Service):
    return service.get_ticket(ticket_id)


@app.patch(
    "/tickets/{ticket_id}",
    response_model=Ticket,
    tags=["tickets"],
    summary="Изменить часть данных тикета",
    responses={
        404: {"description": "Тикет не найден"},
        409: {"description": "Переход запрещён"},
    },
)
async def update_ticket(
    ticket_id: int,
    changes: TicketUpdate,
    service: Service,
):
    return service.update_ticket(ticket_id, changes)


@app.delete(
    "/tickets/{ticket_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["tickets"],
    summary="Удалить тикет",
    responses={404: {"description": "Тикет не найден"}},
)
async def delete_ticket(ticket_id: int, service: Service):
    service.delete_ticket(ticket_id)
