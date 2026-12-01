"""抓一次所有來源，存進 SQLite。用法：python -m pipeline.fetch [--list] [--only ID ...]

一個來源出錯不會讓整批失敗；錯誤記進 fetch_log。
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import DEFAULT_CONFIG, DEFAULT_CSV, DEFAULT_DB, REGIONS
from . import db
from .config import ConfigError, Source, load_sources
from .dates import utc_now
from .feed import parse_feed
from .net import PoliteClient, RobotsDisallowed


@dataclass
class SourceResult:
    source: Source
    status: str  # ok / error / robots_blocked
    seen: int = 0
    new: int = 0
    http_status: int | None = None
    message: str = ""


def fetch_source(conn: sqlite3.Connection, client: PoliteClient, source: Source, run_id: str,
                 now: Callable[[], str] = utc_now) -> SourceResult:
    started = now()
    result = SourceResult(source=source, status="error")
    try:
        resp = client.get(source.rss_url)
        result.http_status = resp.status
        if not 200 <= resp.status < 300:
            raise RuntimeError(f"HTTP {resp.status}")
        parsed = parse_feed(resp.body, source.region)
        fetched_at = now()
        result.seen = len(parsed.items)
        result.new = db.insert_items(conn, source, parsed.items, fetched_at)
        result.status = "ok"
        notes = [n for n in (parsed.warning, f"略過 {parsed.skipped} 筆沒標題/連結的項目" if parsed.skipped else "") if n]
        if not parsed.items:
            notes.append("feed 沒有任何項目")
        result.message = "；".join(notes)
    except RobotsDisallowed as e:
        conn.rollback()
        result.status = "robots_blocked"
        result.message = str(e)
    except Exception as e:  # 單一來源失敗不影響其他來源；寫到一半的項目一起撤回
        conn.rollback()
        result.status = "error"
        result.new = 0
        result.message = f"{type(e).__name__}: {e}"
    try:
        db.log_fetch(conn, run_id=run_id, source_id=source.id, url=source.rss_url, started_at=started,
                     finished_at=now(), status=result.status, http_status=result.http_status,
                     items_seen=result.seen, items_new=result.new, message=result.message or None)
        conn.commit()
    except Exception as e:  # 連 log 都寫不進去時，不讓整批停下
        conn.rollback()
        result.message = "；".join(m for m in (result.message, f"fetch_log 寫入失敗：{type(e).__name__}: {e}") if m)
        if result.status == "ok":
            result.status = "error"
            result.new = 0
    return result


def run(conn: sqlite3.Connection, sources: list[Source], client: PoliteClient,
        now: Callable[[], str] = utc_now, out: Callable[[str], None] = print) -> list[SourceResult]:
    run_id = uuid.uuid4().hex[:12]
    stamp = now()
    for s in sources:
        db.upsert_source(conn, s, stamp)
    conn.commit()

    results = []
    for i, s in enumerate(sources, start=1):
        out(f"[{i}/{len(sources)}] {s.region} {s.name} ...")
        results.append(fetch_source(conn, client, s, run_id, now))
    return results


def print_summary(results: list[SourceResult], conn: sqlite3.Connection, out: Callable[[str], None] = print) -> None:
    label = {"ok": "成功", "error": "錯誤", "robots_blocked": "robots 不允許"}
    out("")
    out("來源結果（本次讀到 / 新增）")
    for r in results:
        line = f"  {r.source.region}  {r.source.id:<26} {r.seen:>4} / {r.new:>4}  {label[r.status]}"
        if r.message:
            line += f"  — {r.message}"
        out(line)
    errors = sum(1 for r in results if r.status == "error")
    blocked = sum(1 for r in results if r.status == "robots_blocked")
    out("")
    out(f"本次：{len(results)} 個來源，新增 {sum(r.new for r in results)} 筆，"
        f"錯誤 {errors} 個，robots 不允許 {blocked} 個")
    totals = db.counts_by_region(conn)
    out("資料庫累計：" + "，".join(f"{reg} {totals.get(reg, 0)} 筆" for reg in REGIONS))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pipeline.fetch", description="抓三地 RSS 存進 SQLite")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    ap.add_argument("--only", nargs="+", metavar="ID", help="只抓這些來源 id")
    ap.add_argument("--list", action="store_true", help="只列出來源，不抓")
    args = ap.parse_args(argv)

    try:
        sources, warnings = load_sources(args.csv, args.config)
    except (ConfigError, OSError) as e:
        print(f"來源設定有問題：{e}", file=sys.stderr)
        return 2
    for w in warnings:
        print(f"注意：{w}")
    if args.only:
        unknown = set(args.only) - {s.id for s in sources}
        if unknown:
            print(f"找不到這些來源 id：{', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        sources = [s for s in sources if s.id in set(args.only)]

    if args.list:
        for s in sources:
            print(f"{s.region}  {s.id:<26} {s.name}  {s.rss_url}  ({s.origin})")
        return 0

    conn = db.connect(args.db)
    try:
        results = run(conn, sources, PoliteClient())
        print_summary(results, conn)
        print(f"資料庫：{args.db}")
    finally:
        conn.close()
    return 0 if any(r.status == "ok" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
