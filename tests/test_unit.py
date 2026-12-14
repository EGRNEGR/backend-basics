import asyncio
from datetime import date, timedelta

import httpx
import pytest

from app.calendar import Calendar
from app.errors import DomainError
from app.schemas import NewBooking
from app.services.rules import bounds, gaps, validate


def test_free_intervals():
    left, right = bounds(date(2030, 1, 1))
    hour = timedelta(hours=1)
    busy = [(left + hour, left + 2 * hour), (left + 2 * hour, left + 4 * hour)]
    slots = gaps(left, right, busy)
    assert [(s.starts_at, s.ends_at) for s in slots] == [
        (left, left + hour),
        (left + 4 * hour, right),
    ]


def test_midnight_is_exclusive():
    day = date.today() + timedelta(days=7)
    _, end = bounds(day)
    data = NewBooking(resource_id=1, starts_at=end - timedelta(hours=8), ends_at=end)
    assert validate(data) == day
    data.starts_at += timedelta(minutes=15)
    data.ends_at += timedelta(seconds=1)
    with pytest.raises(DomainError, match="суток"):
        validate(data)


def test_one_lookup_per_date():
    async def run():
        calls = []

        async def handler(request):
            calls.append(request.url.path)
            await asyncio.sleep(0)
            return httpx.Response(200, text="1")

        async with httpx.AsyncClient(
            base_url="http://stub", transport=httpx.MockTransport(handler)
        ) as client:
            calendar = Calendar(client)
            result = await asyncio.gather(*(calendar.workday(date(2026, 1, 1)) for _ in range(5)))
            assert result == [(False, False)] * 5
            assert calls == ["/20260101"]

    asyncio.run(run())


@pytest.mark.parametrize(("code", "attempts"), [(400, 1), (500, 3), (200, 1)])
def test_calendar_failures(code, attempts):
    async def run():
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(code, text="100")

        async with httpx.AsyncClient(
            base_url="http://stub", transport=httpx.MockTransport(handler)
        ) as client:
            calendar = Calendar(client)
            assert await calendar.workday(date(2026, 1, 5)) == (True, True)
            assert len(calls) == attempts

    asyncio.run(run())
