"""Box codes and the Merkle tree the contract verifies."""

import secrets
from datetime import date, datetime, time, timezone

from eth_abi import encode
from eth_utils import keccak
from multiproof import StandardMerkleTree

ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # no 0/O, 1/I/L
LEAF = ["bytes32", "bytes32", "bytes32"]


def b32(text: str) -> bytes:
    raw = text.encode()
    assert len(raw) <= 32, "too long for bytes32"
    return raw.ljust(32, b"\0")


def hex32(value: bytes) -> str:
    return "0x" + value.hex()


def new_secret() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(12))


def normalise(code: str) -> str:
    return "".join(c for c in code.upper() if c.isalnum())


def serial_for(lot: str, n: int) -> str:
    return f"{lot.replace('-', '')}-{n:04d}"


def preimage(serial: str, secret: str) -> bytes:
    """What activateBox receives. Only its hash (the commitment) is ever stored."""
    return keccak(text=f"{serial}:{secret}")


def commitment(serial: str, secret: str) -> bytes:
    return keccak(preimage(serial, secret))


def tree(lot: str, boxes: list[tuple[str, bytes]]) -> StandardMerkleTree:
    return StandardMerkleTree.of([[b32(lot), b32(serial), commit] for serial, commit in boxes], LEAF)


def make_boxes(lot: str, quantity: int):
    """Returns (rows to store, secrets to print once, Merkle root)."""
    codes = [(serial_for(lot, n), new_secret()) for n in range(1, quantity + 1)]
    boxes = [(serial, commitment(serial, secret)) for serial, secret in codes]
    merkle = tree(lot, boxes)
    rows = [
        {
            "serial": serial,
            "commitment": hex32(commit),
            "proof": [p if isinstance(p, str) else hex32(p) for p in merkle.get_proof([b32(lot), b32(serial), commit])],
        }
        for serial, commit in boxes
    ]
    root = merkle.root if isinstance(merkle.root, str) else hex32(merkle.root)
    return rows, codes, root


def expiry_timestamp(day: str) -> int:
    """A lot is valid until the last second of its expiry date, UTC."""
    return int(datetime.combine(date.fromisoformat(day), time(23, 59, 59), timezone.utc).timestamp())


def expiry_day(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).date().isoformat()


def lot_hash(lot: bytes, product: bytes, quantity: int, expiry: int, root: bytes, docs: bytes) -> str:
    """Fingerprint of a lot's fields. The rosette is drawn from it."""
    types = ["bytes32", "bytes32", "uint32", "uint64", "bytes32", "bytes32"]
    return hex32(keccak(encode(types, [lot, product, quantity, expiry, root, docs])))
