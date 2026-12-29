"""A browser that lost the answer asks for the reset again: the demo must not be reset twice."""

from conftest import scan


def test_a_retried_reset_does_not_reset_again(api, genuine):
    body = {"request_id": "9b2f0c3a-1d4e-4f6a-8b7c-5e9d1a2f3c4b"}
    assert api.post("/api/demo/reset", json=body).status_code == 200
    assert scan(api, genuine["serial"], genuine["code"]).json()["status"] == "authentique"
    assert api.post("/api/demo/reset", json=body).status_code == 200  # the retry, after the work was done
    assert scan(api, genuine["serial"], genuine["code"]).json()["status"] == "deja_utilise"  # nothing was wiped
    assert api.post("/api/demo/reset", json={}).status_code == 200  # a new click does reset
    assert scan(api, genuine["serial"], genuine["code"]).json()["status"] == "authentique"
