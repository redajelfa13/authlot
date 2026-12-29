"""The video starts before the story: L-042 does not exist and the manufacturer registers it on screen."""

import re

from conftest import scan


def codes_in(pdf):
    return [c.decode().replace(" ", "")
            for c in re.findall(rb"\(([2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4})\)", pdf)]


def move(api, sender, to, quantity):
    assert api.post("/api/shipments", json={"as": sender, "lot": "L-042", "to": to, "quantity": quantity}).status_code == 200
    waiting = [s for s in api.get("/api/shipments").json() if s["lot"] == "L-042" and not s["accepted"]]
    assert api.post(f"/api/shipments/{waiting[0]['id']}/accept", json={"as": to}).status_code == 200


def test_the_story_can_start_from_an_unregistered_lot(api):
    printed_before = api.get("/api/demo/boxes").json()
    assert api.post("/api/demo/reset", json={"story": True}).status_code == 200
    assert "L-042" not in [lot["lot"] for lot in api.get("/api/lots").json()]

    pdf = api.post("/api/lots", json={"as": "fabricant", "lot": "L-042", "product_ref": "SUN-50",
                                      "product_name": "Solvéane Solaire SPF 50", "quantity": 30,
                                      "expiry": "2028-06-30"}).content
    genuine, copy, unsold, _ = api.get("/api/demo/boxes").json()
    assert genuine["serial"] == "L042-0017" and genuine["code"] == codes_in(pdf)[16] == copy["code"]
    assert unsold == printed_before[2]

    move(api, "fabricant", "distributeur", 30)
    move(api, "distributeur", "pharmacie", 20)
    assert scan(api, genuine["serial"], genuine["code"]).json()["status"] == "authentique"

    # an ordinary reset brings the printed labels back
    assert api.post("/api/demo/reset", json={}).status_code == 200
    assert api.get("/api/demo/boxes").json() == printed_before
