"""人工價格表 prices/manual-prices.csv：讀取＋驗證。

規則：
- url 只收 http(s)；date／checked 要是 YYYY-MM-DD、不能在未來。
- region 只能 jp／cn／tw，currency 要和地區對得上（jp=JPY、cn=CNY、tw=TWD）。
- tax 只能 included／excluded／na；amount 要是正數。
- 同一個 item_id + region 只能有一列；同一個 item_id 的 category、name 要一致。
- verified_by 寫「待確認」的列照樣檢查，但不輸出。
- checked（沒有就用 date）距今超過 STALE_DAYS 天 → 標「待更新」（照樣輸出）。
不合格的列不輸出，錯誤訊息帶行號。
"""

from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import CATEGORY_IDS, PENDING_MARK, REGION_CURRENCY, STALE_DAYS, TAX_VALUES
from .validate import RowError, check_url, parse_date, read_csv, require_columns

REQUIRED = ("item_id", "category", "name", "spec", "region", "amount", "currency", "tax",
            "source", "url", "date", "verified_by", "notes")
MUST_FILL = ("item_id", "category", "name", "region", "amount", "currency", "tax",
             "source", "url", "date", "verified_by")
ITEM_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


@dataclass
class ManualRow:
    line: int
    item_id: str
    category: str
    name: str
    spec: str
    region: str
    amount: float
    currency: str
    tax: str
    source: str
    url: str
    date: str
    checked: str
    verified_by: str
    license: str = ""
    notes: str = ""
    spec_diff: str = ""
    shipping: str = ""
    warranty: str = ""
    stale: bool = False
    age_days: int = 0

    @property
    def pending(self) -> bool:
        return self.verified_by == PENDING_MARK


@dataclass
class ManualResult:
    rows: list[ManualRow] = field(default_factory=list)      # 可輸出的列（含待更新）
    pending: list[ManualRow] = field(default_factory=list)   # verified_by=待確認，不輸出
    errors: list[str] = field(default_factory=list)

    @property
    def stale(self) -> list[ManualRow]:
        return [r for r in self.rows if r.stale]


def _amount(value: str) -> float:
    try:
        v = float(value.replace(",", ""))
    except ValueError:
        raise RowError(f"amount 不是數字：{value!r}") from None
    if not math.isfinite(v) or v <= 0:
        raise RowError(f"amount 要是正數：{value!r}")
    return v


def validate_row(line: int, raw: dict[str, str], today: dt.date) -> ManualRow:
    empty = [k for k in MUST_FILL if not raw.get(k)]
    if empty:
        raise RowError(f"這些欄位是空的：{', '.join(empty)}")
    item_id = raw["item_id"]
    if not ITEM_ID.match(item_id):
        raise RowError(f"item_id 只能用小寫英數與連字號：{item_id!r}")
    category = raw["category"]
    if category not in CATEGORY_IDS:
        raise RowError(f"category 不認得：{category!r}（可用：{', '.join(CATEGORY_IDS)}）")
    region = raw["region"].lower()
    if region not in REGION_CURRENCY:
        raise RowError(f"region 只能是 jp／cn／tw：{raw['region']!r}")
    currency = raw["currency"].upper()
    if currency != REGION_CURRENCY[region]:
        raise RowError(f"幣別和地區對不上：{region} 應該是 {REGION_CURRENCY[region]}，這列寫 {raw['currency']!r}")
    tax = raw["tax"].lower()
    if tax not in TAX_VALUES:
        raise RowError(f"tax 只能是 included／excluded／na：{raw['tax']!r}")
    amount = _amount(raw["amount"])
    url = check_url(raw["url"])
    date = parse_date(raw["date"], "date", today)
    checked = parse_date(raw["checked"], "checked", today) if raw.get("checked") else date
    age = (today - checked).days
    return ManualRow(
        line=line, item_id=item_id, category=category, name=raw["name"], spec=raw.get("spec", ""),
        region=region, amount=amount, currency=currency, tax=tax, source=raw["source"], url=url,
        date=date.isoformat(), checked=checked.isoformat(), verified_by=raw["verified_by"],
        license=raw.get("license", ""), notes=raw.get("notes", ""), spec_diff=raw.get("spec_diff", ""),
        shipping=raw.get("shipping", ""), warranty=raw.get("warranty", ""),
        stale=age > STALE_DAYS, age_days=age,
    )


def load_manual(path: Path, today: dt.date) -> ManualResult:
    result = ManualResult()
    if not path.exists():
        result.errors.append(f"找不到人工價格表：{path}")
        return result
    try:
        require_columns(path, REQUIRED)
    except RowError as e:
        result.errors.append(str(e))
        return result
    seen: dict[tuple[str, str], int] = {}
    first: dict[str, ManualRow] = {}
    for line, raw in read_csv(path):
        try:
            row = validate_row(line, raw, today)
            key = (row.item_id, row.region)
            if key in seen:
                raise RowError(f"{row.item_id} 的 {row.region} 重複（第 {seen[key]} 行已經有了）")
            head = first.get(row.item_id)
            if head and (head.category != row.category or head.name != row.name):
                raise RowError(f"{row.item_id} 的 category／name 和第 {head.line} 行不一致")
        except RowError as e:
            result.errors.append(f"{path.name} 第 {line} 行：{e}")
            continue
        seen[key] = line
        first.setdefault(row.item_id, row)
        (result.pending if row.pending else result.rows).append(row)
    return result
