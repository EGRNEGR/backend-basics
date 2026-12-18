import pytest
from httpx import ASGITransport, AsyncClient

from helpdesk.repository import TicketRepository
from starter import app, get_repository

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    repository = TicketRepository()
    app.dependency_overrides[get_repository] = lambda: repository
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as api:
            yield api
    finally:
        app.dependency_overrides.pop(get_repository)


async def test_pages(client):
    for priority in ["high", "urgent", "low"]:
        result = await client.post(
            "/tickets", json={"title": "Отчёт", "priority": priority}
        )
        assert result.status_code == 201

    page = (await client.get("/tickets")).json()
    assert page["page_size"] == 5
    assert [t["id"] for t in page["items"]] == [3, 2, 1]
    page = (
        await client.get("/tickets?sort_by=priority&order=desc&page=2&page_size=1")
    ).json()
    assert page["total"] == 3
    assert [t["priority"] for t in page["items"]] == ["high"]
    assert (await client.get("/tickets?page_size=21")).json()["page_size"] == 20
    assert (await client.get("/tickets?page=2")).json()["items"] == []


@pytest.mark.parametrize(
    "query", ["page=0", "page_size=-1", "sort_by=title", "order=up"]
)
async def test_invalid_query(client, query):
    assert (await client.get(f"/tickets?{query}")).status_code == 422


async def test_patch_conflict_and_delete(client):
    ticket = (await client.post("/tickets", json={"title": "Отчёт"})).json()
    assert ticket["priority"] == "normal"
    assert ticket["status"] == "open"
    url = f"/tickets/{ticket['id']}"
    patch = {"assignee": "alex", "status": "in_progress"}
    updated = await client.patch(url, json=patch)
    assert updated.status_code == 200
    assert updated.json() == {**ticket, **patch}

    conflict = await client.patch(url, json={"status": "closed", "priority": "urgent"})
    assert conflict.status_code == 409
    assert conflict.json()["detail"]
    assert (await client.get(url)).json() == updated.json()
    assert (await client.patch(url, json={"assignee": None})).json()["assignee"] is None

    response = await client.delete(url)
    assert response.status_code == 204
    assert response.content == b""
    for response in [
        await client.get(url),
        await client.patch(url, json={}),
        await client.delete(url),
    ]:
        assert response.status_code == 404
        assert response.json()["detail"]


async def test_status_path(client):
    await client.post("/tickets", json={"title": "Ошибка"})
    for status in [
        "in_progress",
        "open",
        "in_progress",
        "resolved",
        "in_progress",
        "resolved",
        "closed",
    ]:
        response = await client.patch("/tickets/1", json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status
    assert (
        await client.patch("/tickets/1", json={"status": "open"})
    ).status_code == 409


async def test_validation(client):
    for title in ["", "  "]:
        assert (await client.post("/tickets", json={"title": title})).status_code == 422
    await client.post("/tickets", json={"title": "Отчёт"})
    for patch in [{"title": "Другой"}, {"priority": None}, {"status": None}]:
        assert (await client.patch("/tickets/1", json=patch)).status_code == 422
