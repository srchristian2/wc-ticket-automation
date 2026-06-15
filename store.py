"""
Tiny SQLite store that remembers which listings we've already alerted on,
so the same seat at the same price never emails you twice.

Because a Listing.fingerprint() includes the listed price, a price *drop* on a
seat we've seen produces a new fingerprint and correctly re-alerts.
"""
from __future__ import annotations

import sqlite3
import time

import config


class SeenStore:
    def __init__(self, path: str | None = None) -> None:
        path = path or config.DB_PATH
        self.conn = sqlite3.connect(path)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS seen ("
            "  fingerprint TEXT PRIMARY KEY,"
            "  first_seen  REAL NOT NULL"
            ")"
        )
        self.conn.commit()

    def is_new(self, fingerprint: str) -> bool:
        cur = self.conn.execute(
            "SELECT 1 FROM seen WHERE fingerprint = ?", (fingerprint,)
        )
        return cur.fetchone() is None

    def mark(self, fingerprint: str) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO seen (fingerprint, first_seen) VALUES (?, ?)",
            (fingerprint, time.time()),
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()
