"""The 4 nodes as the network screen shows them, and stopping one of them for the demo."""

import json
import subprocess
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import rlp
from eth_keys import keys
from eth_utils import keccak

from .config import ROOT

# compose service, name on screen. The order is the one of the ports in Settings.rpc_url.
NODES = [("fabricant", "Fabricant"), ("distributeur", "Distributeur"),
         ("pharmacies", "Pharmacies"), ("regulateur", "Régulateur (simulé)")]


class Refused(Exception):
    pass


def rpc(url, method, params=()):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": list(params)}).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=2) as response:
        return json.load(response)["result"]


def signers(block) -> list[str]:
    """The validators who sealed a QBFT block, recovered from the seals inside it."""
    data = lambda name: bytes.fromhex(block[name][2:])
    number = lambda name: int(block[name], 16)
    vanity, validators, vote, round_, seals = rlp.decode(data("extraData"))
    header = [data("parentHash"), data("sha3Uncles"), data("miner"), data("stateRoot"), data("transactionsRoot"),
              data("receiptsRoot"), data("logsBloom"), number("difficulty"), number("number"), number("gasLimit"),
              number("gasUsed"), number("timestamp"), rlp.encode([vanity, validators, vote, round_, []]),
              data("mixHash"), data("nonce")]
    for name, read in (("baseFeePerGas", number), ("withdrawalsRoot", data), ("blobGasUsed", number),
                       ("excessBlobGas", number), ("parentBeaconBlockRoot", data), ("requestsHash", data)):
        if name in block:
            header.append(read(name))
    digest = keccak(rlp.encode(header))
    return [keys.Signature(seal).recover_public_key_from_msg_hash(digest).to_address() for seal in seals]


class Network:
    def __init__(self, settings=None, run=None, height=None, blocks=None):
        self.urls = settings.rpc_url.split(",") if settings else []
        self.compose = settings.compose_file if settings else None
        self.run = run or self._compose
        self.height = height or self._height
        self.blocks = blocks or self._blocks
        self.lock = threading.Lock()

    @property
    def available(self):
        """False when this server does not run the nodes itself, as in the API tests."""
        return self.run != self._compose or bool(self.compose)

    def status(self):
        with ThreadPoolExecutor(len(NODES)) as pool:
            heights = list(pool.map(self.height, range(len(NODES))))
        nodes = [{"node": node, "name": name, "up": h is not None, "height": h}
                 for (node, name), h in zip(NODES, heights)]
        return {"nodes": nodes, "blocks": self.blocks(), "controls": self.available}

    def stop(self, node):
        with self.lock:  # two clicks must not stop two nodes
            index = self._index(node)
            down = [name for i, (other, name) in enumerate(NODES) if i != index and self.height(i) is None]
            if down:
                raise Refused(f"Le nœud {down[0]} est déjà arrêté ou redémarre. Avec deux nœuds arrêtés, "
                              "le registre se bloque : attendez qu'il réponde.")
            self.run("stop", node)

    def start(self, node):
        with self.lock:
            self._index(node)
            self.run("start", node)

    def _index(self, node):
        names = [n for n, _ in NODES]
        if node not in names or not self.available:
            raise Refused("Nœud inconnu ou non géré par ce serveur.")
        return names.index(node)

    def _compose(self, verb, node):
        subprocess.run(["docker", "compose", "-f", str(self.compose), verb, node], check=True, capture_output=True)

    def _height(self, index):
        try:
            return int(rpc(self.urls[index % len(self.urls)], "eth_blockNumber"), 16)
        except OSError:
            return None

    def _owners(self):
        """address -> organisation, from the public key each node was generated with."""
        owners = {}
        for i, (_, name) in enumerate(NODES, 1):
            path = ROOT / "chain" / "network" / f"node{i}" / "key.pub"
            if path.exists():
                public = keys.PublicKey(bytes.fromhex(path.read_text().strip().removeprefix("0x")))
                owners[public.to_address()] = name
        return owners

    def _blocks(self, count=6):
        for url in self.urls:
            try:
                head = int(rpc(url, "eth_blockNumber"), 16)
                found = [rpc(url, "eth_getBlockByNumber", [hex(n), False])
                         for n in range(head, max(head - count, 0), -1)]
            except OSError:
                continue
            owners = self._owners()
            name = lambda address: owners.get(address.lower(), address[:10])
            return [{"number": int(b["number"], 16), "at": int(b["timestamp"], 16),
                     "transactions": len(b["transactions"]), "proposer": name(b["miner"]),
                     # other chains, such as the test one, have no seals
                     "signers": [name(a) for a in signers(b)] if len(b.get("extraData", "")) > 200 else []}
                    for b in found]
        return []
