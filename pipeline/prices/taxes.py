"""稅率表 prices/tax-rates.csv（靜態、人工維護）：讀取＋驗證，並做成前端「稅」類的對照品項。

每列都要有來源連結和日期；只有二手資料的列 verified=false（照樣顯示，但來源後面標「未經一手確認」）。
compare 欄有值的列會依同一個 compare id 併成一個三地對照品項。
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field
from pathlib import Path

from . import REGION_CURRENCY
from .validate import RowError, check_url, parse_date, read_csv, require_columns

REQUIRED = ("region", "tax_id", "tax_name", "kind", "rate", "rate_text", "amount", "currency",
            "applies_to", "source", "url", "date", "verified", "compare", "notes")
MUST_FILL = ("region", "tax_id", "tax_name", "kind", "rate_text", "source", "url", "date", "verified")
UNVERIFIED_SUFFIX = "（未經一手確認）"
BASE_TWD = 10000

# compare id → 前端品項的名稱與說明
COMPARE_GROUPS = {
    "tax-sales-standard": {
        "name": f"消費稅／增值稅／營業稅：買未稅 NT${BASE_TWD:,} 等值商品要加的稅",
        "spec": "標準稅率・金額＝NT$10,000 依當天匯率換成當地幣 × 稅率",
        "notes": {"specDiff": "日本消費稅、中國大陸增值稅、台灣營業稅的課稅方式不同；金額只是用標準稅率換算的示意"},
    },
}


@dataclass
class TaxRow:
    line: int
    region: str
    tax_id: str
    tax_name: str
    kind: str
    rate: float | None
    rate_text: str
    amount: float | None
    currency: str
    applies_to: str
    source: str
    url: str
    date: str
    verified: bool
    compare: str
    notes: str

    def as_json(self) -> dict:
        return {
            "region": self.region, "id": self.tax_id, "name": self.tax_name, "kind": self.kind,
            "rate": self.rate, "rateText": self.rate_text, "amount": self.amount,
            "currency": self.currency or None, "appliesTo": self.applies_to, "source": self.source,
            "url": self.url, "date": self.date, "verified": self.verified, "notes": self.notes or None,
        }


@dataclass
class TaxResult:
    rows: list[TaxRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _opt_float(value: str, field_name: str) -> float | None:
    if not value:
        return None
    try:
        v = float(value.replace(",", ""))
    except ValueError:
        raise RowError(f"{field_name} 不是數字：{value!r}") from None
    if not math.isfinite(v) or v < 0:
        raise RowError(f"{field_name} 不能是負數：{value!r}")
    return v


def validate_row(line: int, raw: dict[str, str], today: dt.date) -> TaxRow:
    empty = [k for k in MUST_FILL if not raw.get(k)]
    if empty:
        raise RowError(f"這些欄位是空的：{', '.join(empty)}")
    region = raw["region"].lower()
    if region not in REGION_CURRENCY:
        raise RowError(f"region 只能是 jp／cn／tw：{raw['region']!r}")
    verified = raw["verified"].lower()
    if verified not in ("true", "false"):
        raise RowError(f"verified 只能是 true／false：{raw['verified']!r}")
    rate = _opt_float(raw.get("rate", ""), "rate")
    if rate is not None and rate > 100:
        raise RowError(f"rate 是百分比，不能超過 100：{rate}")
    amount = _opt_float(raw.get("amount", ""), "amount")
    currency = raw.get("currency", "").upper()
    if amount is not None and currency != REGION_CURRENCY[region]:
        raise RowError(f"幣別和地區對不上：{region} 應該是 {REGION_CURRENCY[region]}，這列寫 {raw.get('currency')!r}")
    compare = raw.get("compare", "")
    if compare:
        if compare not in COMPARE_GROUPS:
            raise RowError(f"compare 不認得：{compare!r}")
        if rate is None:
            raise RowError("要放進對照（compare）的列一定要有 rate")
    return TaxRow(
        line=line, region=region, tax_id=raw["tax_id"], tax_name=raw["tax_name"], kind=raw["kind"],
        rate=rate, rate_text=raw["rate_text"], amount=amount, currency=currency if amount is not None else "",
        applies_to=raw.get("applies_to", ""), source=raw["source"], url=check_url(raw["url"]),
        date=parse_date(raw["date"], "date", today).isoformat(), verified=verified == "true",
        compare=compare, notes=raw.get("notes", ""),
    )


def load_tax_rates(path: Path, today: dt.date) -> TaxResult:
    result = TaxResult()
    if not path.exists():
        result.errors.append(f"找不到稅率表：{path}")
        return result
    try:
        require_columns(path, REQUIRED)
    except RowError as e:
        result.errors.append(str(e))
        return result
    seen_ids: dict[str, int] = {}
    seen_compare: dict[tuple[str, str], int] = {}
    for line, raw in read_csv(path):
        try:
            row = validate_row(line, raw, today)
            if row.tax_id in seen_ids:
                raise RowError(f"tax_id {row.tax_id} 重複（第 {seen_ids[row.tax_id]} 行）")
            key = (row.compare, row.region)
            if row.compare and key in seen_compare:
                raise RowError(f"{row.compare} 的 {row.region} 重複（第 {seen_compare[key]} 行）")
        except RowError as e:
            result.errors.append(f"{path.name} 第 {line} 行：{e}")
            continue
        seen_ids[row.tax_id] = line
        if row.compare:
            seen_compare[(row.compare, row.region)] = line
        result.rows.append(row)
    return result


def _money(value: float, currency: str) -> int | float:
    return round(value, 2) if currency == "CNY" else int(round(value))


def build_tax_items(rows: list[TaxRow], to_twd: dict[str, float]) -> list[dict]:
    """compare 群組 → 前端品項：金額 = NT$BASE_TWD 換成當地幣 × 稅率。"""
    items = []
    for gid, meta in COMPARE_GROUPS.items():
        prices: dict[str, dict | None] = {}
        for r in rows:
            if r.compare != gid:
                continue
            cur = REGION_CURRENCY[r.region]
            rate_twd = to_twd.get(cur)
            if not rate_twd:
                continue
            local_base = BASE_TWD / rate_twd
            prices[r.region] = {
                "amount": _money(local_base * r.rate / 100, cur),
                "currency": cur,
                "tax": "na",
                "source": f"{r.source}・稅率 {r.rate_text}" + ("" if r.verified else UNVERIFIED_SUFFIX),
                "url": r.url,
                "date": r.date,
                "rate": r.rate,
                "rateText": r.rate_text,
                "verified": r.verified,
                "checked": r.date,
            }
        if not prices:
            continue
        items.append({
            "id": gid,
            "category": "tax",
            "name": meta["name"],
            "spec": meta["spec"],
            "prices": {reg: prices.get(reg) for reg in REGION_CURRENCY},
            "notes": dict(meta["notes"]),
        })
    return items
