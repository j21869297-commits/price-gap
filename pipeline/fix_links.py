"""一次性修正：把資料庫裡已經存的重複網址（https://a.comhttps://a.com/x）改成正確的連結。

只更新 items.link；修正後會和現有連結撞到（UNIQUE）的不改、也不刪，列出來給人看。
用法：python -m pipeline.fix_links [--db ...] [--dry-run]
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import DEFAULT_DB
from . import db
from .feed import repair_doubled_url


@dataclass
class FixResult:
    fixed: list[tuple[int, str, str]] = field(default_factory=list)      # (id, 舊, 新)
    conflicts: list[tuple[int, str, str, int]] = field(default_factory=list)  # (id, 舊, 新, 已存在的 id)


def fix_links(conn: sqlite3.Connection, dry_run: bool = False) -> FixResult:
    res = FixResult()
    planned: dict[str, int] = {}  # 這次已預定要改成的新網址 → item id（dry-run 沒寫入，也要一起判斷衝突）
    for row in conn.execute("SELECT id, link FROM items ORDER BY id").fetchall():
        new = repair_doubled_url(row["link"])
        if new == row["link"]:
            continue
        other = conn.execute("SELECT id FROM items WHERE link = ?", (new,)).fetchone()
        if other is not None:
            res.conflicts.append((row["id"], row["link"], new, other["id"]))
            continue
        if new in planned:
            res.conflicts.append((row["id"], row["link"], new, planned[new]))
            continue
        planned[new] = row["id"]
        if not dry_run:
            conn.execute("UPDATE items SET link = ? WHERE id = ?", (new, row["id"]))
        res.fixed.append((row["id"], row["link"], new))
    if not dry_run:
        conn.commit()
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pipeline.fix_links", description="修正資料庫裡的重複網址")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--dry-run", action="store_true", help="只列出，不寫入")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    try:
        res = fix_links(conn, args.dry_run)
    finally:
        conn.close()
    verb = "會修正" if args.dry_run else "已修正"
    print(f"{verb} {len(res.fixed)} 筆")
    for iid, old, new in res.fixed:
        print(f"  item {iid}: {old} -> {new}")
    print(f"撞到現有連結而沒改的：{len(res.conflicts)} 筆")
    for iid, old, new, other in res.conflicts:
        print(f"  item {iid}: {old} -> {new}（已存在於 item {other}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
