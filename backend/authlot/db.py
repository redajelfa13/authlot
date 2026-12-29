"""Off-chain data: product sheets, box proofs, scan log, alerts, demo accounts. No secret codes."""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS accounts (org TEXT PRIMARY KEY, name TEXT, city TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS lots (
  lot TEXT PRIMARY KEY, product_ref TEXT, product_name TEXT, maker TEXT,
  quantity INTEGER, expiry TEXT, docs_hash TEXT);
CREATE TABLE IF NOT EXISTS boxes (serial TEXT PRIMARY KEY, lot TEXT, commitment TEXT, proof TEXT);
CREATE TABLE IF NOT EXISTS scans (
  id INTEGER PRIMARY KEY, serial TEXT, at REAL, kind TEXT, city TEXT, result TEXT);
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY, rule TEXT, serial TEXT, at REAL, explanation TEXT, UNIQUE(rule, serial));
"""
TABLES = ["meta", "accounts", "lots", "boxes", "scans", "alerts"]


def connect(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA secure_delete = ON")
    db.executescript(SCHEMA)
    return db
