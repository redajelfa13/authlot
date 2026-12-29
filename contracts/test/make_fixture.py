"""Builds test/fixture.json with the Merkle library the backend uses. The codes are test values."""

import json
from pathlib import Path

from eth_utils import keccak
from multiproof import StandardMerkleTree

LOT = b"L-042".ljust(32, b"\0")
boxes = []
for n in range(1, 6):  # odd count, so the tree is not a perfect binary tree
    serial = f"BOX-{n:04d}".encode().ljust(32, b"\0")
    preimage = keccak(text=f"test box {n}")
    boxes.append((serial, preimage))

tree = StandardMerkleTree.of(
    [[LOT, serial, keccak(preimage)] for serial, preimage in boxes],
    ["bytes32", "bytes32", "bytes32"],
)

hex_ = lambda b: "0x" + bytes(b).hex()
fixture = {
    "root": hex_(tree.root) if isinstance(tree.root, bytes) else tree.root,
    "serials": [hex_(s) for s, _ in boxes],
    "preimages": [hex_(p) for _, p in boxes],
}
for i, (serial, preimage) in enumerate(boxes):
    proof = tree.get_proof([LOT, serial, keccak(preimage)])
    fixture[f"proof{i}"] = [p if isinstance(p, str) else hex_(p) for p in proof]

Path(__file__).with_name("fixture.json").write_text(json.dumps(fixture, indent=1) + "\n")
