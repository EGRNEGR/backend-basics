import asyncio

from tests.acceptance.conftest import idem, slot


async def test_two_owners_compete(alice, bob, booking_payload):
    results = await asyncio.gather(
        *[owner.post("/bookings", json=booking_payload, headers=idem()) for owner in (alice, bob)]
    )
    try:
        assert sorted(r.status_code for r in results) == [201, 409]
        assert (
            next(r for r in results if r.status_code == 409).json()["error"]["code"] == "SLOT_TAKEN"
        )
    finally:
        if results[1].status_code == 201:
            await bob.post(f"/bookings/{results[1].json()['id']}/cancel")


async def test_same_key_in_parallel(alice, booking_payload):
    headers = idem()
    results = await asyncio.gather(
        *[alice.post("/bookings", json=booking_payload, headers=headers) for _ in range(4)]
    )
    assert all(r.status_code == 201 for r in results)
    assert len({r.json()["id"] for r in results}) == 1


async def test_replay_does_not_restore_cancelled(bob, booking_payload):
    headers = idem()
    first = await bob.post("/bookings", json=booking_payload, headers=headers)
    url = f"/bookings/{first.json()['id']}"
    await bob.post(url + "/cancel")
    again = await bob.post("/bookings", json=booking_payload, headers=headers)
    assert again.json() == first.json()
    assert (await bob.get(url)).json()["status"] == "cancelled"


async def test_private_booking(alice, bob, booking_payload):
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    url = f"/bookings/{created.json()['id']}"
    assert (await bob.get(url)).status_code == 403
    assert (await bob.post(url + "/confirm")).status_code == 403
    page = await bob.get("/bookings", params={"resource_id": booking_payload["resource_id"]})
    assert page.json()["data"] == []


async def test_concurrent_quota(alice, resource):
    results = await asyncio.gather(
        *[
            alice.post("/bookings", json=slot(resource["id"], hour=hour), headers=idem())
            for hour in range(8, 14)
        ]
    )
    assert sorted(r.status_code for r in results) == [201] * 5 + [409]
    assert (
        next(r for r in results if r.status_code == 409).json()["error"]["code"]
        == "BOOKING_LIMIT_REACHED"
    )


async def test_from_inclusive_to_exclusive(alice, resource):
    room_id = resource["id"]
    for hour in (9, 10, 11):
        await alice.post("/bookings", json=slot(room_id, hour=hour), headers=idem())
    params = {
        "resource_id": room_id,
        "from": slot(room_id, 10)["starts_at"],
        "to": slot(room_id, 11)["starts_at"],
        "sort": "-starts_at",
    }
    response = await alice.get("/bookings", params=params)
    assert response.json()["pagination"]["total"] == 1
