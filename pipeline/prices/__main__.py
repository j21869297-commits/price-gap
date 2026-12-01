"""手動跑一次價格 pipeline：python -m pipeline.prices [--out data/prices.json]

匯率（Frankfurter）抓不到就中止、不覆蓋舊的 prices.json；其他來源失敗只寫進 notices。
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

from ..dates import utc_now
from ..net import PoliteClient
from . import DEFAULT_OUT, MANUAL_CSV, TAX_CSV
from .build import build_prices, local_label, write_json_atomic
from .fuel import FuelError, fetch_fuel
from .fx import FxError, fetch_fx
from .manual import load_manual
from .taxes import load_tax_rates


def run(client: PoliteClient, *, out: Path = DEFAULT_OUT, manual_csv: Path = MANUAL_CSV,
        tax_csv: Path = TAX_CSV, today: dt.date | None = None, updated_label: str | None = None) -> dict:
    """抓取＋組裝＋寫檔，回傳寫出的資料。匯率失敗丟 FxError（不寫檔）。"""
    today = today or dt.date.today()
    fx = fetch_fx(client)
    fuel_items, fuel_error = None, None
    try:
        fuel_items = fetch_fuel(client)
    except FuelError as e:
        fuel_error = str(e)
    data = build_prices(
        fx=fx, manual=load_manual(manual_csv, today), tax=load_tax_rates(tax_csv, today),
        fuel_items=fuel_items, fuel_error=fuel_error, generated_at=utc_now(),
        updated_label=updated_label or local_label(),
    )
    write_json_atomic(data, out)
    return data


def summary(data: dict) -> str:
    lines = []
    fx = data["fx"]
    lines.append(f"匯率（{fx['date']}，{fx['source']}）：1 JPY = {fx['toTWD']['JPY']} TWD、1 CNY = {fx['toTWD']['CNY']} TWD")
    chk = fx.get("check", {})
    if chk.get("status") == "ok":
        for r in chk["comparison"]:
            lines.append(f"  台銀對照 {r['currency']}：{r['check']}（差 {r['diffPct']}%{'，超過門檻' if r['over'] else ''}）")
    else:
        lines.append(f"  台銀對照：沒拿到（{chk.get('message')}）")
    names = {c["id"]: c["name"] for c in data["categories"]}
    for cid, n in data["meta"]["itemsByCategory"].items():
        lines.append(f"{names[cid]}：{n} 個品項")
    for it in data["items"]:
        parts = []
        for reg in ("jp", "cn", "tw"):
            p = it["prices"].get(reg)
            parts.append(f"{reg}={p['amount']} {p['currency']}" if p else f"{reg}=—")
        lines.append(f"  - {it['name']}：{'、'.join(parts)}")
    meta = data["meta"]
    if meta["pending"]:
        lines.append(f"待確認（不輸出）：{len(meta['pending'])} 列")
    if meta["stale"]:
        lines.append(f"待更新：{len(meta['stale'])} 列")
    if meta["fuelError"]:
        lines.append(f"油價：{meta['fuelError']}")
    for e in meta["errors"]:
        lines.append(f"[警告] {e}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pipeline.prices", description="價格 pipeline 第一版 → data/prices.json")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--manual", type=Path, default=MANUAL_CSV)
    ap.add_argument("--tax", type=Path, default=TAX_CSV)
    args = ap.parse_args(argv)
    try:
        data = run(PoliteClient(), out=args.out, manual_csv=args.manual, tax_csv=args.tax)
    except FxError as e:
        print(f"匯率抓不到，這次不更新 prices.json：{e}", file=sys.stderr)
        return 1
    print(summary(data))
    print(f"輸出：{args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
