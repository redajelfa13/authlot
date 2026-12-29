"""The blockchain side: demo keys, deployment, transactions and events."""

import json
import logging
import time

from eth_account import Account
from web3 import Web3
from web3.exceptions import ContractCustomError
from web3.middleware import ExtraDataToPOAMiddleware
from web3.providers import JSONBaseProvider

from .config import ROOT

# shortcut: one server holds every organisation's key. In production each keeps its own.
ORGS = ["fabricant", "distributeur", "pharmacie", "regulateur", "fabricant2", "pharmacie2"]
FOUNDERS = ORGS[:4]
ARTIFACT = ROOT / "contracts" / "out" / "AuthLot.sol" / "AuthLot.json"
EVENTS = ["LotRegistered", "Shipped", "Accepted", "BoxActivated", "LotRecalled"]


class Halted(Exception):
    """No block can be produced, so nothing can be recorded."""


class Nodes(JSONBaseProvider):
    """Talks to one node and moves to the next when it stops answering.

    A transaction is the exception: it is sent once. web3's own retry is off because it would resend it.
    """

    def __init__(self, urls):
        super().__init__()
        self.nodes = [Web3.HTTPProvider(url, request_kwargs={"timeout": 5}, exception_retry_configuration=None)
                      for url in urls]
        self.current = 0

    def next(self):
        self.current = (self.current + 1) % len(self.nodes)

    def make_request(self, method, params):
        for attempt in range(len(self.nodes)):
            try:
                return self.nodes[self.current].make_request(method, params)
            except OSError:
                logging.getLogger(__name__).warning("node %s did not answer %s", self.current + 1, method)
                self.next()
                if method == "eth_sendRawTransaction" or attempt == len(self.nodes) - 1:
                    raise


def load_keys(path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        keys = {"_warning": "DEMO KEYS. Never use them outside this local demo."}
        keys |= {org: "0x" + Account.create().key.hex().removeprefix("0x") for org in ORGS}
        path.touch(mode=0o600)
        path.write_text(json.dumps(keys, indent=1))
    keys = json.loads(path.read_text())
    return {org: Account.from_key(keys[org]) for org in ORGS}


class Chain:
    def __init__(self, settings):
        self.settings = settings
        self.nodes = Nodes(settings.rpc_url.split(","))
        self.w3 = Web3(self.nodes)
        # QBFT block headers carry the validators' seals, longer than web3 accepts by default
        self.w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
        self.accounts = load_keys(settings.secrets_dir / "demo_keys.json")
        self.artifact = json.loads(ARTIFACT.read_text())
        self.contract = None
        self.deploy_block = 0
        self.errors = {
            Web3.to_hex(Web3.keccak(text=f"{e['name']}()")[:4]): e["name"]
            for e in self.artifact["abi"]
            if e["type"] == "error" and not e["inputs"]
        }

    def attach(self, address, block) -> bool:
        if not self.w3.eth.get_code(address):
            return False
        self.contract = self.w3.eth.contract(address=address, abi=self.artifact["abi"])
        self.deploy_block = block
        return True

    def halted(self) -> bool:
        for _ in self.nodes.nodes:  # one node may lag behind while the network is fine
            try:
                if time.time() - self.w3.eth.get_block("latest").timestamp <= self.settings.stale_after:
                    return False
            except OSError:
                return True  # no node answered
            self.nodes.next()
        return True

    def error_name(self, error: ContractCustomError) -> str:
        return self.errors.get(str(error.data)[:10], "Unknown")

    def _sign_and_send(self, org, call, nonce, gas):
        account = self.accounts[org]
        tx = {"from": account.address, "nonce": nonce, "gasPrice": 0, "chainId": self.w3.eth.chain_id}
        if gas:
            tx["gas"] = gas
        signed = account.sign_transaction(call.build_transaction(tx))
        try:
            self.w3.eth.send_raw_transaction(signed.raw_transaction)
        except OSError:
            pass  # the node may have taken it before dying: look for its receipt elsewhere, don't resend
        return signed.hash

    def _nonce(self, org):
        return self.w3.eth.get_transaction_count(self.accounts[org].address, "pending")

    def _wait(self, tx_hash):
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30, poll_latency=0.2)
        if receipt.status != 1:
            raise RuntimeError(f"transaction {Web3.to_hex(tx_hash)} failed")
        return receipt

    def send(self, org, call):
        """One transaction. A contract refusal raises ContractCustomError before anything is sent."""
        if self.halted():
            raise Halted
        return self._wait(self._sign_and_send(org, call, self._nonce(org), gas=None))

    def send_many(self, calls):
        """Independent transactions that can share a block. Fixed gas: estimates would be stale."""
        nonces, hashes = {}, []
        for org, call in calls:
            nonces.setdefault(org, self._nonce(org))
            hashes.append(self._sign_and_send(org, call, nonces[org], gas=600_000))
            nonces[org] += 1
        return [self._wait(h) for h in hashes]

    def deploy(self):
        factory = self.w3.eth.contract(abi=self.artifact["abi"], bytecode=self.artifact["bytecode"]["object"])
        call = factory.constructor(*[self.accounts[o].address for o in FOUNDERS])
        receipt = self._wait(self._sign_and_send("fabricant", call, self._nonce("fabricant"), gas=4_000_000))
        self.attach(receipt.contractAddress, receipt.blockNumber)

    def events(self, lot32: bytes | None = None):
        found = []
        for name in EVENTS:
            filters = {"lotId": lot32} if lot32 else None
            found += self.contract.events[name]().get_logs(argument_filters=filters, from_block=self.deploy_block)
        return sorted(found, key=lambda e: (e.blockNumber, e.logIndex))
