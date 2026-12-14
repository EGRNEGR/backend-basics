import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path

import httpx
import yaml
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine

from app import handlers
from app.calendar import Calendar
from app.config import Settings
from app.routers import bookings, rooms, system
from app.services import cleanup


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    timeout = httpx.Timeout(2.0, connect=0.5, read=1.0)
    try:
        async with httpx.AsyncClient(
            base_url=settings.calendar_base_url, timeout=timeout
        ) as client:
            app.state.engine = engine
            app.state.calendar = Calendar(client)
            task = asyncio.create_task(cleanup.run(engine))
            try:
                yield
            finally:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
    finally:
        await engine.dispose()


app = FastAPI(lifespan=lifespan)
handlers.register(app)
for router in (system.router, rooms.router, bookings.router):
    app.include_router(router, prefix="/api/v1")

contract = Path(__file__).resolve().parents[1] / "openapi.yaml"
app.openapi_schema = yaml.safe_load(contract.read_text(encoding="utf-8"))
