"""匯率：Frankfurter API（主，免 key）＋ 臺灣銀行牌告 CSV（對照）。

輸出 fx.toTWD：1 單位外幣 = 多少新台幣（前端用它互換 JPY、CNY、TWD）。
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field

from ..dates import utc_now
from ..net import FetchError, PoliteClient, RobotsDisallowed
from . import FX_DIFF_WARN_PCT

# Frankfurter v2（v1 只有 ECB 參考匯率，沒有 TWD）。預設是多來源混合匯率。
FRANKFURTER_URL = "https://api.frankfurter.dev/v2/rates?base=TWD&quotes=CNY,JPY"
FRANKFURTER_HOME = "https://frankfurter.dev/"
FRANKFURTER_NAME = "Frankfurter API（多來源混合匯率）"
# 臺灣銀行牌告匯率 CSV（robots.txt 允許 /xrt）
BOT_URL = "https://rate.bot.com.tw/xrt/flcsv/0/day"
BOT_HOME = "https://rate.bot.com.tw/xrt?Lang=zh-TW"
BOT_NAME = "臺灣銀行牌告匯率（即期買入／賣出的中價）"

FOREIGN = ("JPY", "CNY")
_CODE = re.compile(r"\b([A-Z]{3})\b")


class FxError(Exception):
    pass


@dataclass
class FxRates:
    date: str
    to_twd: dict[str, float]           # 含 TWD: 1
    dates: dict[str, str] = field(default_factory=dict)  # 各幣別的匯率日期


def _round(v: float) -> float:
    return float(f"{v:.6g}")


def parse_frankfurter(body: bytes) -> FxRates:
    """解析 v2 /rates 回應：[{date, base, quote, rate}, ...]，base 必須是 TWD。"""
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise FxError(f"Frankfurter 回應不是 JSON：{e}") from None
    if not isinstance(data, list):
        raise FxError("Frankfurter 回應格式不對（應該是清單）")
    to_twd: dict[str, float] = {"TWD": 1.0}
    dates: dict[str, str] = {}
    for row in data:
        if not isinstance(row, dict):
            continue
        base, quote, rate, date = row.get("base"), row.get("quote"), row.get("rate"), row.get("date")
        if base != "TWD" or quote not in FOREIGN:
            continue
        if not isinstance(rate, (int, float)) or isinstance(rate, bool) or rate <= 0:
            raise FxError(f"Frankfurter 的 {quote} 匯率不合理：{rate!r}")
        if not isinstance(date, str) or len(date) != 10:
            raise FxError(f"Frankfurter 的 {quote} 沒有日期")
        to_twd[quote] = _round(1.0 / rate)   # 1 TWD = rate 外幣 → 1 外幣 = 1/rate TWD
        dates[quote] = date
    missing = [c for c in FOREIGN if c not in to_twd]
    if missing:
        raise FxError(f"Frankfurter 回應缺少 {', '.join(missing)}")
    return FxRates(date=min(dates.values()), to_twd=to_twd, dates=dates)


def _num(s: str) -> float | None:
    try:
        v = float((s or "").strip())
    except ValueError:
        return None
    return v if v > 0 else None


def parse_bot_csv(body: bytes, content_type: str = "") -> dict[str, dict[str, float | None]]:
    """解析臺灣銀行牌告 CSV。

    每列：幣別, 本行買入, 現金, 即期, 遠期…, 本行賣出, 現金, 即期, 遠期…
    用「本行買入」「本行賣出」兩個標記找欄位，不寫死欄位位置。0 代表沒有掛牌，存成 None。
    回應是網頁（例如機器人驗證頁）時丟 FxError，不嘗試繞過。
    """
    head = body.lstrip()[:200].lower()
    if "html" in (content_type or "").lower() or head.startswith(b"<"):
        raise FxError("臺灣銀行回傳的是網頁（可能是機器人驗證頁），不是 CSV；依專案規則不繞過驗證")
    text = None
    for enc in ("utf-8-sig", "big5"):
        try:
            text = body.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise FxError("臺灣銀行 CSV 編碼無法辨識")
    out: dict[str, dict[str, float | None]] = {}
    for row in csv.reader(io.StringIO(text)):
        cells = [c.strip() for c in row]
        if len(cells) < 4 or "本行買入" not in cells or "本行賣出" not in cells:
            continue
        m = _CODE.search(cells[0].upper())   # 「USD」或「美金 (USD)」都認得
        if not m:
            continue
        cur = m.group(1)
        b, s = cells.index("本行買入"), cells.index("本行賣出")
        if len(cells) <= s + 2:
            continue
        out[cur] = {
            "cash_buy": _num(cells[b + 1]), "spot_buy": _num(cells[b + 2]),
            "cash_sell": _num(cells[s + 1]), "spot_sell": _num(cells[s + 2]),
        }
    if not out:
        raise FxError("臺灣銀行 CSV 裡找不到任何幣別列（格式可能改了）")
    return out


def bot_to_twd(table: dict[str, dict[str, float | None]]) -> dict[str, float]:
    """取即期買入／賣出的中價；即期沒掛牌的幣別不算。"""
    out = {}
    for cur in FOREIGN:
        row = table.get(cur)
        if row and row["spot_buy"] and row["spot_sell"]:
            out[cur] = _round((row["spot_buy"] + row["spot_sell"]) / 2)
    return out


def compare_fx(primary: dict[str, float], check: dict[str, float],
               threshold: float = FX_DIFF_WARN_PCT) -> list[dict]:
    rows = []
    for cur in FOREIGN:
        if cur not in primary or cur not in check:
            continue
        diff = abs(check[cur] - primary[cur]) / primary[cur] * 100
        rows.append({"currency": cur, "primary": primary[cur], "check": check[cur],
                     "diffPct": round(diff, 2), "over": diff > threshold})
    return rows


def fx_notices(fx: dict, threshold: float = FX_DIFF_WARN_PCT) -> list[str]:
    """匯率相關的注意事項（日期、來源、台銀對照結果）。"""
    notes = [f"匯率取 {fx['date']} 的 {FRANKFURTER_NAME}，不是即時匯率，也不是銀行實際買賣價；換算後的價格只用來比較大小。"]
    chk = fx.get("check") or {}
    if chk.get("status") == "ok":
        over = [r for r in chk["comparison"] if r["over"]]
        if over:
            detail = "、".join(f"{r['currency']} 差 {r['diffPct']}%（Frankfurter {r['primary']}／台銀 {r['check']}）"
                              for r in over)
            notes.append(f"注意：匯率來源之間差超過 {threshold:g}%：{detail}。換算結果誤差可能較大，請自行再確認。")
        else:
            notes.append(f"已用臺灣銀行牌告（即期中價）對照，JPY、CNY 差距都在 {threshold:g}% 以內。")
    else:
        notes.append(f"這次沒有拿到臺灣銀行牌告做對照（{chk.get('message') or '未知原因'}），匯率只有單一來源。")
    return notes


def fetch_fx(client: PoliteClient) -> dict:
    """抓 Frankfurter（失敗就丟 FxError，整次輸出中止）和台銀（失敗只記在 check）。"""
    try:
        resp = client.get(FRANKFURTER_URL)
    except (RobotsDisallowed, FetchError, OSError) as e:
        raise FxError(f"Frankfurter 抓取失敗：{e}") from None
    if resp.status != 200:
        raise FxError(f"Frankfurter 回 HTTP {resp.status}")
    rates = parse_frankfurter(resp.body)
    fx = {
        "date": rates.date,
        "label": f"{rates.date}（Frankfurter）",
        "source": FRANKFURTER_NAME,
        "url": FRANKFURTER_HOME,
        "toTWD": rates.to_twd,
        "apiUrl": FRANKFURTER_URL,
        "fetchedAt": utc_now(),
        "datesByCurrency": rates.dates,
    }
    check: dict = {"source": BOT_NAME, "url": BOT_HOME, "csvUrl": BOT_URL}
    try:
        bot = client.get(BOT_URL)
        check["fetchedAt"] = utc_now()
        if bot.status != 200:
            raise FxError(f"臺灣銀行回 HTTP {bot.status}")
        bot_rates = bot_to_twd(parse_bot_csv(bot.body, bot.headers.get("content-type", "")))
        if not bot_rates:
            raise FxError("臺灣銀行 CSV 沒有 JPY／CNY 的即期牌價")
        check.update(status="ok", toTWD=bot_rates, comparison=compare_fx(rates.to_twd, bot_rates))
    except (RobotsDisallowed, FetchError, FxError, OSError) as e:
        check.update(status="unavailable", message=str(e))
    fx["check"] = check
    return fx
