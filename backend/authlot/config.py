"""Where things are. Everything listens on and talks to this PC only."""

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    rpc_url: str = "http://127.0.0.1:8545"
    db_path: Path = ROOT / "data" / "authlot.sqlite"
    secrets_dir: Path = ROOT / "secrets"
    labels_dir: Path = ROOT / "labels"
    base_url: str = "http://127.0.0.1:8000"
    stale_after: float = 30  # seconds without a block before the network counts as halted
    compose_file: Path | None = ROOT / "chain" / "docker-compose.yml"  # None: never touch Docker
