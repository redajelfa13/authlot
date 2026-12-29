"""API tests run against a real chain: a throwaway anvil by default, or AUTHLOT_TEST_RPC (Besu)."""

import os
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from web3 import Web3

from authlot.app import create_app
from authlot.config import Settings

ROOT = Path(__file__).resolve().parents[2]
ON_BESU = "AUTHLOT_TEST_RPC" in os.environ


class Clock:
    """Server time for the scan log, so tests can move it."""

    offset = 0.0

    def __call__(self):
        return time.time() + self.offset


@pytest.fixture(scope="session")
def rpc():
    if ON_BESU:
        yield os.environ["AUTHLOT_TEST_RPC"]
        return
    image = next(
        line.split("=", 1)[1]
        for line in (ROOT / "scripts/versions.sh").read_text().splitlines()
        if line.startswith("FOUNDRY_IMAGE=")
    )
    name = f"authlot-anvil-{os.getpid()}"
    subprocess.run(
        ["docker", "run", "-d", "--rm", "--name", name, "-p", "127.0.0.1:18545:8545", "--entrypoint", "anvil",
         image, "--host", "0.0.0.0", "--block-time", "1", "--gas-price", "0", "--base-fee", "0", "--chain-id", "1337"],
        check=True, capture_output=True,
    )
    url = "http://127.0.0.1:18545"
    try:
        for _ in range(100):
            if Web3(Web3.HTTPProvider(url)).is_connected():
                break
            time.sleep(0.2)
        yield url
    finally:
        subprocess.run(["docker", "stop", name], capture_output=True)


@pytest.fixture(scope="session")
def env(rpc, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("authlot")
    clock = Clock()
    settings = Settings(
        rpc_url=rpc, db_path=tmp / "authlot.sqlite", secrets_dir=tmp / "secrets", labels_dir=tmp / "labels",
        stale_after=30 if ON_BESU else 4, compose_file=None,
    )
    with TestClient(create_app(settings, clock=clock)) as client:
        yield client, settings, clock


@pytest.fixture
def api(env):
    """A client on a freshly reset demo."""
    client, settings, clock = env
    clock.offset = 0
    assert client.post("/api/demo/reset", json={}).status_code == 200
    client.settings, client.clock = settings, clock
    return client


@pytest.fixture
def genuine(api):
    return api.get("/api/demo/boxes").json()[0]


def scan(api, serial, code, city=None):
    return api.post(f"/api/box/{serial}/verify", json={"code": code, "city": city})
