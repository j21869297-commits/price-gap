"""配對與比較結果的 SQLite 表。每次執行（run）各自一份，舊結果保留。"""

from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS analysis_runs (
    id            TEXT PRIMARY KEY,
    started_at    TEXT NOT NULL,
    finished_at   TEXT,
    status        TEXT NOT NULL CHECK (status IN ('running', 'ok', 'error')),
    params_json   TEXT NOT NULL,
    stats_json    TEXT,
    message       TEXT
);

-- 一個事件 = 一或多則報導同一件事的項目。只有一個地區報導的也記（region_count = 1）。
CREATE TABLE IF NOT EXISTS events (
    id            INTEGER PRIMARY KEY,
    run_id        TEXT NOT NULL REFERENCES analysis_runs(id),
    event_key     TEXT NOT NULL,             -- 這次執行內的編號 E1、E2…
    regions       TEXT NOT NULL,             -- 'CN,JP,TW'（排序過）
    region_count  INTEGER NOT NULL,
    item_count    INTEGER NOT NULL,
    confidence    TEXT NOT NULL CHECK (confidence IN ('高', '中', '低')),
    reason        TEXT NOT NULL,
    method        TEXT NOT NULL CHECK (method IN ('claude', 'rule', 'fallback')),
    needs_review  INTEGER NOT NULL DEFAULT 0, -- 1 = 待人工確認（低信心或 claude 失敗）
    first_time    TEXT,
    last_time     TEXT,
    UNIQUE (run_id, event_key)
);
CREATE INDEX IF NOT EXISTS idx_events_run ON events (run_id);

CREATE TABLE IF NOT EXISTS event_items (
    event_id       INTEGER NOT NULL REFERENCES events(id),
    item_id        INTEGER NOT NULL REFERENCES items(id),
    attached_by    TEXT NOT NULL,             -- claude / rule / single / fallback
    sent_to_claude INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (event_id, item_id)
);

CREATE TABLE IF NOT EXISTS comparisons (
    id            INTEGER PRIMARY KEY,
    run_id        TEXT NOT NULL REFERENCES analysis_runs(id),
    event_id      INTEGER NOT NULL REFERENCES events(id),
    status        TEXT NOT NULL CHECK (status IN ('ok', 'error', 'skipped')),
    basis         TEXT NOT NULL DEFAULT '僅依標題比較',
    model         TEXT,
    result_json   TEXT,
    note          TEXT,
    created_at    TEXT NOT NULL,
    UNIQUE (run_id, event_id)
);
"""


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
