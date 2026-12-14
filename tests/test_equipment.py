import pytest

from tests.acceptance.conftest import idem


@pytest.fixture
def path(resource):
    return f"/resources/{resource['id']}/equipment"


async def test_equipment_list(admin, alice, resource, path):
    assert (await alice.get(path)).json() == []
    added = await admin.post(path, json={"kind": "projector"})
    assert added.status_code == 201
    assert (await alice.get(path)).json() == [{"resource_id": resource["id"], "kind": "projector"}]


async def test_install_requires_admin(alice, path):
    assert (await alice.post(path, json={"kind": "board"})).status_code == 403


async def test_remove_requires_admin(admin, alice, path):
    await admin.post(path, json={"kind": "video"})
    assert (await alice.delete(f"{path}/video")).status_code == 403


async def test_duplicate_equipment(admin, path):
    item = {"kind": "board"}
    await admin.post(path, json=item)
    response = await admin.post(path, json=item)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ALREADY_INSTALLED"


async def test_filter_before_pagination(admin, alice, path):
    params = {"equipment": "video", "limit": 1, "is_active": True}
    before = (await alice.get("/resources", params=params)).json()["pagination"]["total"]
    await admin.post(path, json={"kind": "video"})
    after = (await alice.get("/resources", params=params)).json()
    assert after["pagination"]["total"] == before + 1
    assert len(after["data"]) == 1


async def test_cannot_remove_until_cancel(admin, alice, path, booking_payload):
    await admin.post(path, json={"kind": "board"})
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    bid = created.json()["id"]
    assert (await alice.post(f"/bookings/{bid}/confirm")).status_code == 200
    conflict = await admin.delete(f"{path}/board")
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "EQUIPMENT_IN_USE"
    assert (await alice.get(path)).json()[0]["kind"] == "board"
    await alice.post(f"/bookings/{bid}/cancel")
    assert (await admin.delete(f"{path}/board")).status_code == 204
    assert (await alice.get(path)).json() == []


async def test_missing_equipment(admin, path):
    assert (await admin.delete(f"{path}/board")).status_code == 404


async def test_bad_kind(admin, path):
    assert (await admin.post(path, json={"kind": "unknown"})).status_code == 422
