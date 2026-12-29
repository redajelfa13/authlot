"""What the screens need beyond the actions themselves."""

import json
import re
from pathlib import Path

from authlot.seal import rosette

ROOT = Path(__file__).resolve().parents[2]


def test_accounts_say_who_and_where(api):
    accounts = {a["org"]: a for a in api.get("/api/accounts").json()}
    assert accounts["pharmacie"] == {"org": "pharmacie", "name": "Pharmacie Zellivane", "city": "Fès", "role": "pharmacie"}


def test_stock_of_an_organisation(api):
    stock = {s["lot"]: s["quantity"] for s in api.get("/api/stock/distributeur").json()}
    assert stock == {"L-042": 400, "L-043": 140}  # L-017 is shipped to it but not accepted yet


def test_lot_carries_its_seal_and_recall_reason(api):
    lot = api.get("/api/lots/L-042").json()
    assert lot["seal"] == api.get("/api/lots/L-042/integrity").json()["chain_hash"]
    assert lot["recall_reason"] is None
    assert "Conservateur" in api.get("/api/lots/L-031").json()["recall_reason"]


def test_altering_the_database_does_not_move_the_recorded_seal(api):
    before = api.get("/api/lots/L-042").json()["seal"]
    api.post("/api/demo/tamper", json={})
    assert api.get("/api/lots/L-042").json()["seal"] == before


def test_events_are_dated(api):
    assert all(e["at"] > 1_700_000_000 for e in api.get("/api/lots/L-042/events").json())


def test_qr_image_of_a_box(api):
    r = api.get("/api/box/L042-0017/qr.svg")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml")
    assert b"<svg" in r.content


def test_python_seal_draws_the_same_shape_as_the_browser():
    """The printed label and the screen must show the same rosette."""
    fixture = json.loads((ROOT / "frontend/src/rosette.fixture.json").read_text())
    ours, theirs = rosette(fixture["hash"]), fixture["rings"]
    assert len(ours) == 26
    for mine, browser in zip([ours[i] for i in (0, 2, 10, 18)], theirs):
        mine_points = [float(n) for p in mine["points"] for n in p]
        their_points = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", browser)]
        assert len(mine_points) == len(their_points)
        assert max(abs(a - b) for a, b in zip(mine_points, their_points)) <= 0.051


def test_looking_again_at_a_checked_box_shows_news_and_records_nothing(api):
    """The pharmacist's screen refreshes itself: that must not count as scans."""
    box = api.get("/api/demo/boxes").json()[0]
    url = f"/api/pharmacy/box/pharmacie/{box['serial']}"
    for _ in range(8):  # more than the "too many checks" threshold
        assert api.get(url).json()["activated"] is False
    assert api.get("/api/alerts").json() == []
    api.post(f"/api/box/{box['serial']}/verify", json={"code": box["code"]})
    after = api.get(url).json()
    assert after["activated"] is True and after["lot_received"] is True
    assert api.get("/api/alerts").json() == []
