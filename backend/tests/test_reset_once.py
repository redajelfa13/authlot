"""A browser that lost the answer asks for the reset again: the demo must not be reset twice."""

import threading


def test_a_reset_asked_again_while_running_does_not_run_twice(api, monkeypatch):
    chain = api.app.state.service.chain
    deploy, deployed = chain.deploy, []
    monkeypatch.setattr(chain, "deploy", lambda: (deployed.append(1), deploy())[1])
    answers = []
    ask = lambda: answers.append(api.post("/api/demo/reset", json={}).status_code)
    first, second = threading.Thread(target=ask), threading.Thread(target=ask)
    first.start()
    while not deployed:
        first.join(0.05)
    second.start()
    first.join()
    second.join()
    assert answers == [200, 200] and len(deployed) == 1
    assert api.post("/api/demo/reset", json={}).status_code == 200 and len(deployed) == 2  # a later one does run
