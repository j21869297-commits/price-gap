"""把最近一次成功的配對／比較結果匯出成 data/export.json。

結構盡量對上 web/mock-data.json（meta、index.stats、regions、focus、timeline），
另外多一個 events（所有涵蓋 ≥2 地的事件，跟 focus 同樣的並排結構）和 singleRegion（只有一地報導的事件）。
每則項目都帶原文連結、來源、抓取時間。

用法：python -m pipeline.export [--db ...] [--run RUN_ID] [--out data/export.json]
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

from . import DATA_DIR, DEFAULT_CONFIG, DEFAULT_CSV, DEFAULT_DB, REGIONS
from . import db, store
from .clean import ensure_schema as ensure_clean_schema
from .config import ConfigError, Source, load_sources
from .dates import utc_now
from .feed import repair_doubled_url
from .compare import MAX_TITLES_PER_REGION
from .policy import claude_allowed

DEFAULT_OUT = DATA_DIR / "export.json"
BASIS = "僅依標題比較"
NOTICE_COUNTS = "三地來源數量不同，筆數差不等於資訊差。"
NOTICE_TITLES = "我們只保存標題、連結與日期，不存全文；所有比較都僅依標題，標題沒寫不代表報導內文沒有。"
NOTICE_SINGLE = "「只有一地報導」是指在本工具的來源與時間窗內只找到這一地的報導，不代表其他地區完全沒有報導。"
NOTICE_JIJI = "時事通信的項目照常顯示，但不參與跨地配對與比較（不送進 claude），所以它的獨家報導一律列為「只有一地報導」。"
NOTICE_PENDING = "信心為「低」的跨地配對列為「待確認的跨地配對」，不算進兩地／三地事件數，也不算進 coverage。"
REVIEW_CROSS_STRAIT = "兩岸議題，用詞請人工確認"

REGION_INFO = {
    "JP": {"id": "jp", "name": "日本", "code": "JP", "lang": "ja"},
    "CN": {"id": "cn", "name": "中國", "code": "CN", "lang": "zh-Hans"},
    "TW": {"id": "tw", "name": "台灣", "code": "TW", "lang": "zh-Hant"},
}


def latest_run(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT id FROM analysis_runs WHERE status='ok' ORDER BY finished_at DESC LIMIT 1").fetchone()
    return row["id"] if row else None


def _items_by_event(conn: sqlite3.Connection, run_id: str) -> dict[int, list[dict]]:
    rows = conn.execute(
        """SELECT ei.event_id, ei.attached_by, ei.sent_to_claude, i.id, i.region, i.source_id,
                  COALESCE(s.name, i.source_id) AS source_name, i.title, i.link, i.published_utc, i.fetched_at,
                  c.clean_title, c.norm_link
           FROM event_items ei JOIN events e ON e.id = ei.event_id
           JOIN items i ON i.id = ei.item_id
           LEFT JOIN items_clean c ON c.item_id = i.id
           LEFT JOIN sources s ON s.id = i.source_id
           WHERE e.run_id = ?
           ORDER BY i.region, COALESCE(i.published_utc, i.fetched_at), i.id""",
        (run_id,),
    ).fetchall()
    out: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        out[r["event_id"]].append({
            "id": r["id"],
            "region": r["region"].lower(),
            "source": r["source_name"],
            "sourceId": r["source_id"],
            "title": r["title"],
            "cleanTitle": r["clean_title"],
            "link": r["norm_link"] or repair_doubled_url(r["link"]),  # 可點的連結：正規化後（去追蹤參數、修重複網址）
            "rawLink": r["link"],                                    # feed 原始連結
            "normLink": r["norm_link"],
            "publishedUtc": r["published_utc"],
            "fetchedAt": r["fetched_at"],
            "attachedBy": r["attached_by"],
            "sentToClaude": bool(r["sent_to_claude"]),
            "claudeAllowed": claude_allowed(r["source_id"], r["link"], r["source_name"]),
        })
    return out


def _side_by_side(ev: sqlite3.Row, items: list[dict], comp: dict | None) -> dict:
    """跟 mock-data.json 的 focus 同樣結構：title / summary / matchConfidence / items[region, headline, ...]。"""
    by_region: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        by_region[it["region"]].append(it)
    comp_regions = {r["region"].lower(): r for r in (comp or {}).get("regions", [])}
    sides = []
    for code in REGIONS:
        reg = code.lower()
        if reg not in by_region:
            continue
        its = by_region[reg]
        cr = comp_regions.get(reg)
        allowed = [it for it in its if it["claudeAllowed"]]
        head = (allowed or its)[0]  # headline 優先用可送 claude 的項目（比較用的就是這些標題）
        sides.append({
            "region": reg,
            "headline": head["cleanTitle"] or head["title"],
            "articles": len(its),
            # 比較時實際用了幾則標題（可送 claude 的，每地最多 MAX_TITLES_PER_REGION 則）；沒有比較結果時為 0
            "comparedCount": min(len(allowed), MAX_TITLES_PER_REGION) if cr else 0,
            "emphasis": cr["emphasis"] if cr else None,
            "missing": cr["missing"] if cr else None,
            "tone": cr["angle"] if cr else None,  # mock 的 tone 欄：這裡是「標題切入角度」的描述，不是評價
            "wording": cr["wording"] if cr else [],
            "links": its,
        })
    first = items[0] if items else {}
    cross_strait = bool((comp or {}).get("cross_strait"))
    review_notes = []
    if ev["needs_review"]:
        review_notes.append("配對信心低或 claude 配對失敗，請人工確認是否同一事件" if ev["confidence"] == "低"
                            or ev["method"] == "fallback" else "請人工確認")
    if cross_strait:
        review_notes.append(REVIEW_CROSS_STRAIT)
    return {
        "id": ev["event_key"],
        "title": (comp or {}).get("title") or first.get("cleanTitle") or first.get("title"),
        "summary": (comp or {}).get("summary"),
        "basis": BASIS,
        "matchConfidence": ev["confidence"],
        "matchReason": ev["reason"],
        "matchMethod": ev["method"],
        "needsReview": bool(ev["needs_review"]) or cross_strait,  # 兩岸議題一律待人工確認
        "reviewNote": "；".join(review_notes) or None,
        "pendingMatch": ev["confidence"] == "低",  # 低信心的跨地配對：不算進兩地／三地與 coverage
        "regions": [r.lower() for r in ev["regions"].split(",")],
        "firstTime": ev["first_time"],
        "lastTime": ev["last_time"],
        "differences": (comp or {}).get("differences", []),
        "crossStrait": (comp or {}).get("cross_strait"),
        "terms": (comp or {}).get("terms", []),
        "comparisonStatus": None,
        "items": sides,
    }


def configured_source_counts(conn: sqlite3.Connection,
                             active_sources: list[Source] | None = None) -> tuple[dict[str, int], str]:
    """各地「目前設定裡啟用」的來源數（CSV 已確認 + feeds.toml 加減），不算 sources 表裡已停用的。"""
    if active_sources is None:
        try:
            active_sources, _ = load_sources(DEFAULT_CSV, DEFAULT_CONFIG)
        except (ConfigError, OSError) as e:
            rows = conn.execute("SELECT region, COUNT(*) AS n FROM sources GROUP BY region").fetchall()
            return ({r["region"]: r["n"] for r in rows},
                    f"讀不到來源設定（{e}），改用資料庫 sources 表，可能含已停用的來源")
    counts: dict[str, int] = defaultdict(int)
    for s in active_sources:
        counts[s.region] += 1
    return dict(counts), "目前來源設定中啟用的來源數（sources/news-sources.csv 已確認 + pipeline/feeds.toml）"


def build_export(conn: sqlite3.Connection, run_id: str | None = None,
                 active_sources: list[Source] | None = None) -> dict:
    store.ensure_schema(conn)
    ensure_clean_schema(conn)
    run_id = run_id or latest_run(conn)
    if run_id is None:
        raise RuntimeError("還沒有成功的配對執行，請先跑 compare.cmd")
    run = conn.execute("SELECT * FROM analysis_runs WHERE id=?", (run_id,)).fetchone()
    stats = json.loads(run["stats_json"] or "{}")
    items_by_event = _items_by_event(conn, run_id)
    comps = {
        r["event_id"]: r for r in conn.execute("SELECT * FROM comparisons WHERE run_id=?", (run_id,)).fetchall()
    }
    events = conn.execute("SELECT * FROM events WHERE run_id=? ORDER BY id", (run_id,)).fetchall()

    multi, single = [], []
    region_items: dict[str, int] = defaultdict(int)
    region_unique: dict[str, int] = defaultdict(int)
    region_events: dict[str, int] = defaultdict(int)
    region_shared: dict[str, int] = defaultdict(int)
    data_times: list[str] = []
    for ev in events:
        items = items_by_event.get(ev["id"], [])
        for it in items:
            region_items[it["region"]] += 1
            data_times.append(it["publishedUtc"] or it["fetchedAt"])
        regs = [r.lower() for r in ev["regions"].split(",")]
        pending = ev["region_count"] >= 2 and ev["confidence"] == "低"
        if not pending:  # 待確認的跨地配對不算進 coverage（分子分母都不算）
            for reg in regs:
                region_events[reg] += 1
                if ev["region_count"] >= 2:
                    region_shared[reg] += 1
        if ev["region_count"] >= 2:
            c = comps.get(ev["id"])
            comp = json.loads(c["result_json"]) if c is not None and c["status"] == "ok" else None
            side = _side_by_side(ev, items, comp)
            side["comparisonStatus"] = c["status"] if c is not None else None
            side["comparisonNote"] = c["note"] if c is not None else None
            multi.append(side)
        else:
            region_unique[regs[0]] += 1
            single.append({
                "id": ev["event_key"],
                "region": regs[0],
                "title": items[0]["cleanTitle"] if items else None,
                "articles": len(items),
                "matchConfidence": ev["confidence"],
                "matchReason": ev["reason"],
                "matchMethod": ev["method"],
                "needsReview": bool(ev["needs_review"]),
                "items": items,
            })

    def rank(e):
        return (e["needsReview"], -len(e["regions"]), e["comparisonStatus"] != "ok", {"高": 0, "中": 1, "低": 2}[e["matchConfidence"]],
                -sum(s["articles"] for s in e["items"]))
    multi.sort(key=rank)
    focus = multi[0] if multi else None

    counts = {
        "three_region": sum(1 for e in multi if len(e["regions"]) == 3 and not e["pendingMatch"]),
        "two_region": sum(1 for e in multi if len(e["regions"]) == 2 and not e["pendingMatch"]),
        "single_region": len(single),
        "pending_cross_region": sum(1 for e in multi if e["pendingMatch"]),
        # 匯出層的待確認總數：配對待確認 + 兩岸議題（一律待確認）
        "needs_review_total": sum(1 for e in multi if e["needsReview"]) + sum(1 for s in single if s["needsReview"]),
        "cross_strait": sum(1 for e in multi if e["crossStrait"]),
    }

    sources_cfg, sources_cfg_note = configured_source_counts(conn, active_sources)
    sources_with_items = {r["region"]: r["n"] for r in conn.execute(
        """SELECT i.region, COUNT(DISTINCT i.source_id) AS n FROM event_items ei
           JOIN events e ON e.id = ei.event_id JOIN items i ON i.id = ei.item_id
           WHERE e.run_id = ? GROUP BY i.region""", (run_id,)).fetchall()}

    regions = []
    for code in REGIONS:
        reg = code.lower()
        n_ev = region_events.get(reg, 0)
        regions.append({
            **REGION_INFO[code],
            "sources": sources_with_items.get(code, 0),
            "sourcesConfigured": sources_cfg.get(code, 0),
            "articles": region_items.get(reg, 0),
            "unique": region_unique.get(reg, 0),
            "coverage": round(100 * region_shared.get(reg, 0) / n_ev) if n_ev else 0,
        })

    by_day: dict[str, dict[str, int]] = defaultdict(lambda: {"jp": 0, "cn": 0, "tw": 0})
    for items in items_by_event.values():
        for it in items:
            by_day[(it["publishedUtc"] or it["fetchedAt"])[:10]][it["region"]] += 1

    return {
        "_note": "pipeline 產出的真資料（本機使用，不公開再發布）。" + BASIS + "。" + NOTICE_COUNTS,
        "meta": {
            "isDemo": False,
            "runId": run_id,
            "generatedAt": utc_now(),
            "updated": run["finished_at"],
            "dataFrom": min(data_times) if data_times else None,
            "dataTo": max(data_times) if data_times else None,
            "period": f"{(min(data_times) or '')[:10]} ～ {(max(data_times) or '')[:10]}" if data_times else "",
            "basis": BASIS,
            "notices": [NOTICE_COUNTS, NOTICE_TITLES, NOTICE_SINGLE, NOTICE_JIJI, NOTICE_PENDING],
            "sourcesByRegion": {c.lower(): sources_with_items.get(c, 0) for c in REGIONS},
            "sourcesConfiguredByRegion": {c.lower(): sources_cfg.get(c, 0) for c in REGIONS},
            "sourcesConfiguredNote": sources_cfg_note,
            "itemsByRegion": {c.lower(): region_items.get(c.lower(), 0) for c in REGIONS},
            "params": json.loads(run["params_json"]),
            "definitions": {
                "sources": "本次配對範圍內有項目的來源數",
                "articles": "本次配對範圍內的項目數",
                "unique": "只有這一地報導的事件數",
                "coverage": "這一地的事件中，也有其他地區報導的比例（%）",
                "tone": "標題切入角度的描述，不是評價",
            },
        },
        "index": {
            "label": "配對結果",
            "cadence": "手動執行時更新",
            "stats": [
                {"label": "事件總數", "value": str(len(events)), "unit": "件"},
                {"label": "三地都有報導", "value": str(counts["three_region"]), "unit": "件"},
                {"label": "兩地有報導", "value": str(counts["two_region"]), "unit": "件"},
                {"label": "只有一地報導", "value": str(counts["single_region"]), "unit": "件"},
                {"label": "待確認的跨地配對", "value": str(counts["pending_cross_region"]), "unit": "件"},
                {"label": "待人工確認", "value": str(counts["needs_review_total"]), "unit": "件"},
            ],
        },
        "stats": {**stats, **counts},
        "regions": regions,
        "focus": focus,
        "events": multi,
        "singleRegion": single,
        "timeline": {
            "day": {
                "label": "日",
                "note": "每日項目數（依發布時間，UTC）",
                "points": [{"label": d, "short": d[5:], **v} for d, v in sorted(by_day.items())],
            }
        },
    }


def write_export(conn: sqlite3.Connection, run_id: str | None = None, out: Path | None = None,
                 active_sources: list[Source] | None = None) -> Path:
    out = out or DEFAULT_OUT
    data = build_export(conn, run_id, active_sources)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(out)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pipeline.export", description="匯出配對／比較結果")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--run", default=None, help="執行 id（預設最近一次成功的）")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    try:
        out = write_export(conn, args.run, args.out)
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 1
    finally:
        conn.close()
    print(f"匯出：{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
