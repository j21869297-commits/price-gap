"""把匯率、人工價格、油價、稅率組成 data/prices.json（結構對上 web/mock-data.json），並原子寫入。"""

from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
from pathlib import Path

from . import CATEGORY_DEFS, REGION_CURRENCY, REGIONS, STALE_DAYS
from .fx import fx_notices
from .manual import ManualResult, ManualRow
from .taxes import TaxResult, build_tax_items

STALE_MARK = "（待更新）"
REGION_PROSE = {"jp": "日本", "cn": "中國大陸", "tw": "台灣"}  # 內文用「中國大陸」（地區短標籤才用「中國」）
N_REFERENCE = "價格只是參考：通路、促銷、地區都會讓價格不同，下單前請自己再查一次。"
N_TAX = ("含稅與未稅要分開看：每個價格都標「含稅」「未稅」或「不適用」，混在一起比較時價差會失真。"
         "稅類的金額是用稅率換算的示意，不是商品價格。")
N_MANUAL = (f"3C 與大麥克是人工整理的價格，每月更新一次；超過 {STALE_DAYS} 天沒有重新查證的會標「待更新」。"
            "只有二手資料、還沒在官網確認的品項不顯示。")
N_SCOPE = "第一版只有：3C 代表商品、油價、稅率、食品。房、新車在第二版；美妝／藥妝、潮流／戶外暫停。"
N_FOOD = "食品第一版只有大麥克（三地）；台灣糧價、日本 e-Stat 物價還沒接上。"
N_FUEL_OK = "油價：台灣用台灣中油牌價；日本、中國大陸第一版還沒有可查證的一手來源，先不列。辛烷值標示方法各地不同，只能近似比較。"
N_TAX_UNVERIFIED = "稅率標「未經一手確認」的（{names}），還沒找到官方原文核對，只當參考。"


def _num(v: float) -> int | float:
    return int(v) if float(v).is_integer() else v


def _manual_price(row: ManualRow) -> dict:
    p = {
        "amount": _num(row.amount),
        "currency": row.currency,
        "tax": row.tax,
        "source": row.source + (STALE_MARK if row.stale else ""),
        "url": row.url,
        "date": row.date,
        "checked": row.checked,
        "verifiedBy": row.verified_by,
        "stale": row.stale,
    }
    if row.license:
        p["license"] = row.license
    if row.notes:
        p["note"] = row.notes
    return p


def _manual_items(rows: list[ManualRow]) -> dict[str, dict]:
    items: dict[str, dict] = {}
    for r in rows:
        it = items.get(r.item_id)
        if it is None:
            it = items[r.item_id] = {
                "id": r.item_id, "category": r.category, "name": r.name, "spec": r.spec,
                "prices": {reg: None for reg in REGION_CURRENCY}, "notes": {},
            }
        it["prices"][r.region] = _manual_price(r)
        for key, val in (("specDiff", r.spec_diff), ("shipping", r.shipping), ("warranty", r.warranty)):
            if val and key not in it["notes"]:
                it["notes"][key] = val
    return items


def merge_items(manual: ManualResult, auto_items: list[dict], tax_items: list[dict]) -> tuple[list[dict], list[str]]:
    """自動抓的品項 + 人工品項 + 稅類品項。同一品項同一地區兩邊都有時保留自動抓的，並回報衝突。"""
    conflicts: list[str] = []
    by_id: dict[str, dict] = {}
    for it in auto_items:
        by_id[it["id"]] = it
    for item_id, mit in _manual_items(manual.rows).items():
        if item_id not in by_id:
            by_id[item_id] = mit
            continue
        target = by_id[item_id]
        for reg, price in mit["prices"].items():
            if price is None:
                continue
            if target["prices"].get(reg) is not None:
                conflicts.append(f"{item_id} 的 {reg} 自動抓取和人工表都有，保留自動抓取的")
            else:
                target["prices"][reg] = price
    for it in tax_items:
        by_id[it["id"]] = it
    order = {c["id"]: i for i, c in enumerate(CATEGORY_DEFS)}
    items = [it for it in by_id.values() if any(p is not None for p in it["prices"].values())]
    items.sort(key=lambda it: order.get(it["category"], len(order)))  # 穩定排序：同類保留原順序
    for it in items:
        if not it.get("notes"):
            it.pop("notes", None)
    return items, conflicts


def build_prices(*, fx: dict, manual: ManualResult, tax: TaxResult, fuel_items: list[dict] | None,
                 fuel_error: str | None, generated_at: str, updated_label: str) -> dict:
    tax_items = build_tax_items(tax.rows, fx["toTWD"])
    items, conflicts = merge_items(manual, fuel_items or [], tax_items)
    used = {it["category"] for it in items}
    categories = [dict(c) for c in CATEGORY_DEFS if c["id"] in used]

    notices = [N_REFERENCE, *fx_notices(fx), N_TAX, N_MANUAL]
    stale = manual.stale
    if stale:
        names = "、".join(sorted({f"{REGION_PROSE[r.region]}的{r.name}" for r in stale}))
        notices.append(f"待更新：{names} 超過 {STALE_DAYS} 天沒有重新查證。")
    notices.append(N_FUEL_OK if fuel_error is None else f"這次沒有拿到台灣中油油價（{fuel_error}）。")
    bigmac = sorted({r.date for r in manual.rows if r.item_id == "big-mac"})
    if bigmac:
        notices.append("大麥克價格出自 The Economist 大麥克指數（CC BY 4.0，https://github.com/TheEconomist/big-mac-data），"
                       f"資料日期 {'、'.join(bigmac)}。")
    notices.append(N_FOOD)
    unverified = [r for r in tax.rows if not r.verified]
    if unverified:
        notices.append(N_TAX_UNVERIFIED.format(names="、".join(REGION_PROSE[r.region] + r.tax_name for r in unverified)))
    notices.append(N_SCOPE)

    by_cat = {c["id"]: sum(1 for it in items if it["category"] == c["id"]) for c in categories}
    return {
        "_note": "pipeline 產出的價格資料（本機使用，不公開再發布）。價格只是參考；每個價格都附來源連結與日期。",
        "meta": {
            "isDemo": False,
            "dataset": "prices",
            "updated": updated_label,
            "generatedAt": generated_at,
            "cadence": "手動執行時更新（人工價格每月更新）",
            "notices": notices,
            "itemsByCategory": by_cat,
            "pending": [{"id": r.item_id, "region": r.region, "line": r.line} for r in manual.pending],
            "stale": [{"id": r.item_id, "region": r.region, "checked": r.checked, "ageDays": r.age_days}
                      for r in stale],
            "errors": manual.errors + tax.errors + conflicts,
            "fuelError": fuel_error,
            "staleDays": STALE_DAYS,
        },
        "regions": [dict(r) for r in REGIONS],
        "fx": fx,
        "categories": categories,
        "items": items,
        "taxRates": [r.as_json() for r in tax.rows],
    }


def write_json_atomic(data: dict, out: Path) -> Path:
    """先寫同資料夾的暫存檔，fsync 後用 os.replace 換上去；失敗時刪掉暫存檔，舊檔不動。"""
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, prefix=out.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, out)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
    return out


def local_label(now: dt.datetime | None = None) -> str:
    now = (now or dt.datetime.now().astimezone())
    off = now.strftime("%z")
    return now.strftime("%Y-%m-%d %H:%M") + (f"（UTC{off[:3]}:{off[3:]}）" if off else "")
