"""One node going away must not stop the app, and a transaction is never sent twice."""

import json
import threading
import urllib.request
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from fastapi.testclient import TestClient

from authlot.app import create_app

from conftest import scan


class Node(ThreadingHTTPServer):
    """A stand-in node in front of the real chain, which can die on cue."""

    def __init__(self, upstream, sent):
        self.upstream, self.sent, self.dead, self.die_on_send = upstream, sent, False, False
        super().__init__(("127.0.0.1", 0), Forward)
        threading.Thread(target=self.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server_port}"


class Forward(BaseHTTPRequestHandler):
    def do_POST(self):
        node = self.server
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.close_connection = True
        if node.dead:
            return  # hang up without answering
        request = urllib.request.Request(node.upstream, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as response:
            answer = response.read()
        if json.loads(body)["method"] == "eth_sendRawTransaction":
            node.sent.append(body)
            if node.die_on_send:  # the chain has it, the app never hears back
                node.dead = True
                return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    def log_message(self, *args):
        pass


def client_on(settings, tmp_path, rpc_url):
    return TestClient(create_app(replace(settings, rpc_url=rpc_url, db_path=tmp_path / "db.sqlite",
                                         secrets_dir=tmp_path / "secrets", labels_dir=tmp_path / "labels")))


def test_a_dead_first_node_is_skipped(env, rpc, tmp_path):
    with client_on(env[1], tmp_path, f"http://127.0.0.1:1,{rpc}") as api:
        assert api.post("/api/demo/reset", json={}).status_code == 200
        box = api.get("/api/demo/boxes").json()[0]
        assert scan(api, box["serial"], box["code"]).json()["status"] == "authentique"


def test_node_dying_on_a_send_does_not_send_it_again(env, rpc, tmp_path):
    sent = []
    one = rpc.split(",")[0]  # on Besu, rpc lists the four nodes
    first, second = Node(one, sent), Node(one, sent)
    try:
        with client_on(env[1], tmp_path, f"{first.url},{second.url}") as api:
            assert api.post("/api/demo/reset", json={}).status_code == 200
            box = api.get("/api/demo/boxes").json()[0]
            sent.clear()
            first.die_on_send = True
            assert scan(api, box["serial"], box["code"]).json()["status"] == "authentique"
            assert first.dead and len(sent) == 1
    finally:
        first.shutdown()
        second.shutdown()
