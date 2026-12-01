"""SQLite：sources（來源）、items（標題＋連結＋日期）、fetch_log（每次抓取結果與錯誤）。"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from .config import Source
from .feed import Item

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    id          TEXT PRIMARY KEY,
    region      TEXT NOT NULL CHECK (region IN ('JP', 'CN', 'TW')),
    name        TEXT NOT NULL,
    rss_url     TEXT NOT NULL,
    origin      TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

-- 只存標題、連結、發布時間、抓取時間；不存全文與摘要。連結唯一（用來去重）。
CREATE TABLE IF NOT EXISTS items (
    id                   INTEGER PRIMARY KEY,
    link                 TEXT NOT NULL UNIQUE,
    source_id            TEXT NOT NULL,
    region               TEXT NOT NULL CHECK (region IN ('JP', 'CN', 'TW')),
    title                TEXT NOT NULL,
    published_raw        TEXT,              -- feed 裡的原字串
    published_utc        TEXT,              -- 'YYYY-MM-DDTHH:MM:SSZ'；解析不了為 NULL
    published_tz_assumed INTEGER NOT NULL DEFAULT 0,  -- 1 = 原字串沒寫時區，用地區時區推測
    feed_url             TEXT NOT NULL,
    fetched_at           TEXT NOT NULL      -- UTC
);
CREATE INDEX IF NOT EXISTS idx_items_region_pub ON items (region, published_utc);
CREATE INDEX IF NOT EXISTS idx_items_source ON items (source_id);

CREATE TABLE IF NOT EXISTS fetch_log (
    id          INTEGER PRIMARY KEY,
    run_id      TEXT NOT NULL,
    source_id   TEXT NOT NULL,
    url         TEXT NOT NULL,
    started_at  TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('ok', 'error', 'robots_blocked')),
    http_status INTEGER,
    items_seen  INTEGER NOT NULL DEFAULT 0,
    items_new   INTEGER NOT NULL DEFAULT 0,
    message     TEXT
);
CREATE INDEX IF NOT EXISTS idx_fetch_log_run ON fetch_log (run_id);
"""


def connect(path: Path | str) -> sqlite3.Connection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def upsert_source(conn: sqlite3.Connection, source: Source, now: str) -> None:
    conn.execute(
        """INSERT INTO sources (id, region, name, rss_url, origin, updated_at)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET region=excluded.region, name=excluded.name,
               rss_url=excluded.rss_url, origin=excluded.origin, updated_at=excluded.updated_at""",
        (source.id, source.region, source.name, source.rss_url, source.origin, now),
    )


def insert_items(conn: sqlite3.Connection, source: Source, items: Iterable[Item], fetched_at: str) -> int:
    """寫入項目，連結重複的略過。回傳新增筆數。"""
    new = 0
    for it in items:
        cur = conn.execute(
            """INSERT OR IGNORE INTO items
               (link, source_id, region, title, published_raw, published_utc,
                published_tz_assumed, feed_url, fetched_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (it.link, source.id, source.region, it.title, it.published_raw, it.published_utc,
             int(it.tz_assumed), source.rss_url, fetched_at),
        )
        new += cur.rowcount
    return new


def log_fetch(conn: sqlite3.Connection, *, run_id: str, source_id: str, url: str, started_at: str,
              finished_at: str, status: str, http_status: int | None = None, items_seen: int = 0,
              items_new: int = 0, message: str | None = None) -> None:
    conn.execute(
        """INSERT INTO fetch_log (run_id, source_id, url, started_at, finished_at, status,
               http_status, items_seen, items_new, message)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (run_id, source_id, url, started_at, finished_at, status, http_status, items_seen, items_new, message),
    )


def counts_by_region(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute("SELECT region, COUNT(*) AS n FROM items GROUP BY region").fetchall()
    return {r["region"]: r["n"] for r in rows}
