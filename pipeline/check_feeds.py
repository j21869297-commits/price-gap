"""檢查 CSV 裡 rss_status 為「未確認」或「不確定」、且有 RSS 網址的來源。

每個 feed 只請求一次（另加該站 robots.txt；有轉址會跟）。robots 不允許就不請求。
結果寫到 data/feed-check-YYYY-MM-DD.md。不改 sources/ 裡的檔案。
用法：python -m pipeline.check_feeds
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import DATA_DIR, DEFAULT_CSV, DEFAULT_DB, USER_AGENT
from .config import read_csv_rows
from .dates import utc_now
from .feed import FeedError, parse_feed
from .net import PoliteClient, RobotsDisallowed

TO_CHECK = ("未確認", "不確定")


@dataclass
class CheckResult:
    region: str
    name: str
    csv_status: str
    url: str
    robots: str = ""
    http_status: int | None = None
    final_url: str = ""
    valid: str = ""
    item_count: int | None = None
    latest: str = ""
    note: str = ""


def rows_to_check(csv_path: Path) -> list[dict[str, str]]:
    return [r for r in read_csv_rows(csv_path) if r.get("rss_status") in TO_CHECK and r.get("rss_url")]


def check_one(client: PoliteClient, row: dict[str, str]) -> CheckResult:
    res = CheckResult(region=row.get("region", ""), name=row.get("name", ""),
                      csv_status=row.get("rss_status", ""), url=row["rss_url"])
    try:
        allowed, note = client.check_robots(res.url)
    except Exception as e:
        allowed, note = False, f"{type(e).__name__}: {e}"
    res.robots = ("允許" if allowed else "不允許") + (f"（{note}）" if note else "")
    if not allowed:
        res.note = "robots.txt 不允許，未請求 feed"
        return res
    try:
        resp = client.get(res.url)
    except RobotsDisallowed as e:
        res.note = f"轉址後的網站 robots 不允許：{e}"
        return res
    except Exception as e:
        res.note = f"連線失敗：{type(e).__name__}: {e}"
        return res
    res.http_status = resp.status
    if resp.url != res.url:
        res.final_url = resp.url
    if not 200 <= resp.status < 300:
        res.valid = "否"
        return res
    try:
        parsed = parse_feed(resp.body, res.region)
    except FeedError as e:
        res.valid = "否"
        res.note = str(e)
        return res
    res.valid = f"是（{parsed.version}）" if parsed.version else "否（無法判定格式，但有項目）"
    res.item_count = len(parsed.items)
    dates = [i.published_utc for i in parsed.items if i.published_utc]
    res.latest = max(dates) if dates else "（項目沒有可解析的日期）"
    res.note = parsed.warning
    return res


def _cell(v) -> str:
    return "" if v is None else str(v).replace("|", "\\|").replace("\n", " ")


def robots_blocked_from_db(db_path: Path) -> list[dict[str, str]]:
    """CSV 已確認、但最近一次 run.cmd 被 robots 擋下的來源（讀 fetch_log，不發請求）。"""
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """SELECT s.region, s.name, s.rss_url, f.finished_at, f.message
               FROM fetch_log f JOIN sources s ON s.id = f.source_id
               WHERE f.id IN (SELECT MAX(id) FROM fetch_log GROUP BY source_id)
                 AND f.status = 'robots_blocked'
               ORDER BY s.region, s.id"""
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        conn.close()
    return [dict(r) for r in rows]


def render_markdown(results: list[CheckResult], checked_at: str,
                    blocked: list[dict[str, str]] | None = None) -> str:
    lines = [
        f"# RSS 檢查（{checked_at[:10]}）",
        "",
        f"- 檢查時間（UTC）：{checked_at}",
        f"- 範圍：`sources/news-sources.csv` 中 rss_status 為「未確認」或「不確定」且有 RSS 網址的列，共 {len(results)} 個。",
        f"- 方法：每站先讀 robots.txt（User-Agent `{USER_AGENT}`），允許才請求 feed 一次；請求間隔至少 2 秒、逾時 15 秒。",
        "- 「最新項目日期」已轉成 UTC。這份報告只供維護來源清單時參考，本工具沒有改 `sources/`。",
        "",
        "| 地區 | 名稱 | CSV 狀態 | RSS 網址 | robots.txt | HTTP | 有效 RSS/Atom | 項目數 | 最新項目日期（UTC） | 備註 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        url = r.url + (f"<br>→ {r.final_url}" if r.final_url else "")
        lines.append("| " + " | ".join(_cell(v) for v in (
            r.region, r.name, r.csv_status, url, r.robots, r.http_status, r.valid,
            r.item_count, r.latest, r.note)) + " |")
    if blocked:
        lines += [
            "",
            "## run.cmd 抓取時被 robots.txt 禁止的來源",
            "",
            "取自 `data/info-gap.sqlite` 的 fetch_log（每個來源最近一次的紀錄），這裡沒有另外發請求。"
            "這些來源 run.cmd 抓不到；若已從清單移除，紀錄時間會停在最後一次抓的時候。",
            "",
            "| 地區 | 名稱 | RSS 網址 | 最近一次（UTC） | 紀錄 |",
            "|---|---|---|---|---|",
        ]
        for b in blocked:
            lines.append("| " + " | ".join(_cell(b.get(k)) for k in (
                "region", "name", "rss_url", "finished_at", "message")) + " |")
    lines.append("")
    return "\n".join(lines)


def write_report(out: Path, text: str) -> None:
    """同一天跑多次時接在後面，不覆蓋（sources/ 會引用這份檔案當證據）。"""
    if out.exists():
        previous = out.read_text(encoding="utf-8").rstrip("\n")
        text = f"{previous}\n\n---\n\n{text}"
    out.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pipeline.check_feeds")
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--out-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = ap.parse_args(argv)

    rows = rows_to_check(args.csv)
    client = PoliteClient()
    results = []
    for i, row in enumerate(rows, start=1):
        print(f"[{i}/{len(rows)}] {row.get('region')} {row.get('name')} ...")
        results.append(check_one(client, row))
    checked_at = utc_now()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"feed-check-{date.today().isoformat()}.md"
    text = render_markdown(results, checked_at, robots_blocked_from_db(args.db))
    write_report(out, text)
    print(text)
    print(f"報告：{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
