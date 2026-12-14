import asyncio
import random
from datetime import date

import httpx


class Calendar:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self.cache: dict[date, bool] = {}
        self.locks = [asyncio.Lock() for _ in range(32)]

    async def workday(self, day: date) -> tuple[bool, bool]:
        """Возвращает пару (рабочий день, использовано запасное правило)."""
        async with self.locks[day.toordinal() % len(self.locks)]:
            if day in self.cache:
                return self.cache[day], False
            for attempt in range(3):
                try:
                    response = await self.client.get(day.isoformat().replace("-", ""))
                except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                    pass
                except httpx.HTTPError:
                    break
                else:
                    value = response.text.strip()
                    if response.status_code == 200 and value in ("0", "1"):
                        self.cache[day] = value == "0"
                        return self.cache[day], False
                    if not response.is_server_error:
                        break
                if attempt < 2:
                    await asyncio.sleep(0.1 * 2**attempt + random.uniform(0, 0.05))
        return day.weekday() < 5, True
