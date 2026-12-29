"""Every result of section 2 of the brief, and the alerts."""

import logging
import sqlite3

import pytest

from conftest import ON_BESU, scan


def rules(api):
    return {a["rule"] for a in api.get("/api/alerts").json()}


def wrong(code):
    return ("B" if code[0] == "A" else "A") + code[1:]


def test_public_qr_alone_never_says_authentic(api, genuine):
    body = api.get(f"/api/box/{genuine['serial']}").json()
    assert body["status"] == "code_connu"
    assert body["lot"]["lot"] == "L-042"
    assert "grattez" in body["message"].lower()


def test_first_use_of_the_secret_is_authentic(api, genuine):
    body = scan(api, genuine["serial"], genuine["code"], "Fès").json()
    assert body["status"] == "authentique"
    assert api.get(f"/api/box/{genuine['serial']}").json()["status"] == "code_connu"


def test_code_typed_with_spaces_and_lowercase_is_accepted(api, genuine):
    c = genuine["code"].lower()
    assert scan(api, genuine["serial"], f" {c[:4]}-{c[4:8]} {c[8:]} ").json()["status"] == "authentique"


def test_copy_is_caught_with_first_date_and_city(api, genuine):
    scan(api, genuine["serial"], genuine["code"], "Fès")
    body = scan(api, genuine["serial"], genuine["code"], "Agadir").json()
    assert body["status"] == "deja_utilise"
    assert body["first_activation"]["city"] == "Fès"
    assert body["first_activation"]["date"]
    alerts = {a["rule"]: a["explanation"] for a in api.get("/api/alerts").json()}
    assert "déjà" in alerts["code_reutilise"]
    assert "Fès" in alerts["deux_villes"] and "Agadir" in alerts["deux_villes"]
    assert "en moins d’une minute" in alerts["deux_villes"]


def test_two_cities_a_day_apart_is_not_an_impossible_trip(api, genuine):
    scan(api, genuine["serial"], genuine["code"], "Fès")
    api.clock.offset = 86400
    scan(api, genuine["serial"], genuine["code"], "Agadir")
    assert "deux_villes" not in rules(api)


def test_wrong_secret_has_limited_attempts(api, genuine):
    serial, code = genuine["serial"], genuine["code"]
    for left in (4, 3, 2, 1, 0):
        body = scan(api, serial, wrong(code)).json()
        assert (body["status"], body["attempts_left"]) == ("code_faux", left)
    locked = scan(api, serial, code)  # even the right code waits
    assert (locked.status_code, locked.json()["status"]) == (429, "bloque")
    api.clock.offset = 301  # the lock is temporary
    assert scan(api, serial, code).json()["status"] == "authentique"


def test_unknown_serial(api):
    assert api.get("/api/box/L042-9999").json()["status"] == "inconnu"
    body = scan(api, "L042-9999", "ABCDEFGHJKMN").json()
    assert body["status"] == "inconnu"
    assert "pharmacien" in body["message"]


def test_recall_is_shown_before_everything_else(api, genuine):
    scan(api, genuine["serial"], genuine["code"])
    r = api.post("/api/lots/L-042/recall", json={"as": "fabricant", "reason": "Filtre UV non conforme"})
    assert r.status_code == 200, r.text
    for body in (api.get(f"/api/box/{genuine['serial']}").json(), scan(api, genuine["serial"], "WRONG").json()):
        assert body["status"] == "rappele"
        assert "Filtre UV" in body["message"]


def test_expired_lot(api):
    assert api.get("/api/box/L009-0001").json()["status"] == "perime"
    assert scan(api, "L009-0001", "ABCDEFGHJKMN").json()["status"] == "perime"


def test_lot_no_pharmacy_received_cannot_be_authentic(api):
    box = next(b for b in api.get("/api/demo/boxes").json() if b["kind"] == "non_distribue")
    body = scan(api, box["serial"], box["code"]).json()
    assert body["status"] == "non_distribue"
    assert "non_distribue" in rules(api)


@pytest.mark.skipif(ON_BESU, reason="stops block production through anvil; chain/prove.sh covers Besu")
def test_halted_network_never_says_authentic_and_queues_nothing(api, genuine):
    import time

    from web3 import Web3

    node = Web3(Web3.HTTPProvider(api.settings.rpc_url)).provider
    node.make_request("evm_setIntervalMining", [0])
    try:
        time.sleep(api.settings.stale_after + 1.5)
        r = scan(api, genuine["serial"], genuine["code"])
        assert (r.status_code, r.json()["status"]) == (503, "indisponible")
    finally:
        node.make_request("evm_setIntervalMining", [1])
    time.sleep(2)
    assert scan(api, genuine["serial"], genuine["code"]).json()["status"] == "authentique"


def test_pharmacist_check_does_not_use_the_box(api, genuine):
    r = api.post("/api/pharmacy/check", json={"as": "pharmacie", "serial": genuine["serial"]})
    assert r.json()["lot_received"] is True and r.json()["activated"] is False
    assert not rules(api)
    assert scan(api, genuine["serial"], genuine["code"]).json()["status"] == "authentique"


def test_box_seen_at_a_pharmacy_that_never_got_the_lot(api, genuine):
    r = api.post("/api/pharmacy/check", json={"as": "pharmacie2", "serial": genuine["serial"]})
    assert r.json()["lot_received"] is False
    assert "pharmacie_sans_lot" in rules(api)


def test_unusual_number_of_scans(api, genuine):
    for _ in range(5):
        scan(api, genuine["serial"], genuine["code"])
    assert "scans_inhabituels" not in rules(api)
    scan(api, genuine["serial"], genuine["code"])
    assert "scans_inhabituels" in rules(api)


def test_secret_code_is_never_logged_stored_or_echoed(api, genuine, caplog):
    code = genuine["code"]
    with caplog.at_level(logging.DEBUG):
        scan(api, genuine["serial"], code)
        bad = api.post(f"/api/box/{genuine['serial']}/verify", json={"code": code * 10})
    assert bad.status_code == 422 and code not in bad.text
    assert code not in caplog.text
    assert code.encode() not in api.settings.db_path.read_bytes()


def test_scan_city_is_from_a_fixed_list(api, genuine):
    r = api.post(f"/api/box/{genuine['serial']}/verify", json={"code": genuine["code"], "city": "12 rue X, Fès"})
    assert r.status_code == 422


def test_foreign_host_header_is_refused(api):
    assert api.get("/api/lots", headers={"host": "evil.example"}).status_code == 400


def test_a_repeated_request_gets_the_same_answer_not_already_used(api, genuine):
    body = {"code": genuine["code"], "city": "Fès", "request_id": "3f1c9a52-7b1e-4a7e-9a0d-2c6b5e8d4f10"}
    url = f"/api/box/{genuine['serial']}/verify"
    first = api.post(url, json=body).json()
    assert first["status"] == "authentique"
    assert api.post(url, json=body).json() == first  # the browser lost the answer and asked again
    assert rules(api) == set()
    assert scan(api, genuine["serial"], genuine["code"], "Agadir").json()["status"] == "deja_utilise"
