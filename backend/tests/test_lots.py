"""Lots, custody, labels, tamper detection and reset."""

import re
import sqlite3

import pytest
from conftest import scan


def post(api, url, **body):
    return api.post(url, json=body)


def test_new_lot_from_label_to_authentic(api):
    r = post(api, "/api/lots", **{"as": "fabricant"}, lot="L-100", product_name="Solvéane Lait après-soleil",
             product_ref="AFTERSUN", quantity=3, expiry="2028-01-31")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf"
    codes = re.findall(rb"\(([2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4})\)", r.content)
    assert len(codes) == 3 and len(set(codes)) == 3
    code = codes[0].decode().replace(" ", "")
    assert code.encode() not in api.settings.db_path.read_bytes()

    assert post(api, "/api/shipments", **{"as": "fabricant"}, lot="L-100", to="pharmacie", quantity=3).status_code == 200
    shipment = next(s for s in api.get("/api/shipments").json() if s["lot"] == "L-100")
    assert post(api, f"/api/shipments/{shipment['id']}/accept", **{"as": "pharmacie"}).status_code == 200
    assert scan(api, "L100-0001", code).json()["status"] == "authentique"


def test_cannot_ship_more_than_held(api):
    r = post(api, "/api/shipments", **{"as": "distributeur"}, lot="L-042", to="pharmacie", quantity=401)
    assert r.status_code == 409
    assert "stock" in r.json()["detail"]


def test_only_maker_or_regulator_can_recall(api):
    assert post(api, "/api/lots/L-042/recall", **{"as": "distributeur"}, reason="x").status_code == 409
    assert post(api, "/api/lots/L-042/recall", **{"as": "regulateur"}, reason="x").status_code == 200


def test_journey_lists_each_event_with_its_transaction(api):
    events = api.get("/api/lots/L-042/events").json()
    assert [e["event"] for e in events] == ["LotRegistered", "Shipped", "Accepted", "Shipped", "Accepted"]
    assert all(re.fullmatch(r"0x[0-9a-f]{64}", e["tx"]) for e in events)


def test_untouched_database_matches_the_chain(api):
    for lot in api.get("/api/lots").json():
        check = api.get(f"/api/lots/{lot['lot']}/integrity").json()
        assert check["ok"], check
        assert check["db_hash"] == check["chain_hash"]


def test_altered_expiry_is_named_and_the_chain_still_wins(api):
    r = api.post("/api/demo/tamper", json={})
    assert r.status_code == 200
    check = api.get("/api/lots/L-042/integrity").json()
    assert not check["ok"]
    assert [d["field"] for d in check["differences"]] == ["expiry"]
    assert check["differences"][0]["chain"] == "2028-06-30"
    assert check["db_hash"] != check["chain_hash"]
    assert api.get("/api/box/L042-0017").json()["lot"]["expiry"] == "2028-06-30"


def test_swapped_box_record_breaks_the_merkle_root(api):
    with sqlite3.connect(api.settings.db_path) as db:
        db.execute("UPDATE boxes SET commitment = ? WHERE serial = 'L042-0001'", ("0x" + "11" * 32,))
    check = api.get("/api/lots/L-042/integrity").json()
    assert [d["field"] for d in check["differences"]] == ["boxes"]


def test_reset_restores_the_story_with_the_same_codes(api, genuine):
    scan(api, genuine["serial"], genuine["code"])
    api.post("/api/demo/tamper", json={})
    post(api, "/api/lots/L-042/recall", **{"as": "fabricant"}, reason="x")
    r = api.post("/api/demo/reset", json={})
    assert r.status_code == 200 and r.json()["seconds"] > 0
    assert api.get("/api/demo/boxes").json()[0] == genuine
    assert api.get("/api/alerts").json() == []
    assert api.get("/api/lots/L-042/integrity").json()["ok"]
    assert scan(api, genuine["serial"], genuine["code"]).json()["status"] == "authentique"


@pytest.mark.parametrize("change, field", [("product_name = 'Solvéane Solaire SPF 90'", "product_name"),
                                           ("maker = 'fabricant2'", "maker")])
def test_editing_the_name_or_the_maker_is_detected_too(api, change, field):
    with sqlite3.connect(api.settings.db_path) as db:
        db.execute(f"UPDATE lots SET {change} WHERE lot = 'L-042'")
    body = api.get("/api/lots/L-042/integrity").json()
    assert not body["ok"] and body["db_hash"] != body["chain_hash"]
    assert [d["field"] for d in body["differences"]] == [field]


def test_a_box_of_another_lot_is_ready_for_after_the_recall(api):
    """The demo recalls L-042, then stops a node: another box must still be there to verify."""
    other = api.get("/api/demo/boxes").json()[3]
    assert other["kind"] == "autre" and other["serial"] == "L043-0001"
    assert api.post("/api/lots/L-042/recall", json={"as": "fabricant", "reason": "Essai"}).status_code == 200
    assert scan(api, other["serial"], other["code"]).json()["status"] == "authentique"
