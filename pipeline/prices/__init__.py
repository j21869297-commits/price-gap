"""價格 pipeline 第一版：匯率、人工價格表、油價（台灣中油）、稅率表 → data/prices.json。

手動執行（prices.cmd 或 `python -m pipeline.prices`），不排程。
結構對上 web/mock-data.json（meta、regions、fx.toTWD、categories、items[].prices{jp,cn,tw}）。
"""

from __future__ import annotations

from .. import DATA_DIR, PROJECT_ROOT

PRICES_DIR = PROJECT_ROOT / "prices"
MANUAL_CSV = PRICES_DIR / "manual-prices.csv"
TAX_CSV = PRICES_DIR / "tax-rates.csv"
DEFAULT_OUT = DATA_DIR / "prices.json"

# 前端的地區代號 → 幣別（幣別和地區要對得上）
REGION_CURRENCY = {"jp": "JPY", "cn": "CNY", "tw": "TWD"}
REGIONS = [
    {"id": "jp", "name": "日本", "code": "JP", "lang": "ja", "currency": "JPY"},
    {"id": "cn", "name": "中國", "code": "CN", "lang": "zh-Hans", "currency": "CNY"},
    {"id": "tw", "name": "台灣", "code": "TW", "lang": "zh-Hant", "currency": "TWD"},
]
TAX_VALUES = ("included", "excluded", "na")

# 類別定義（順序就是畫面順序）。輸出時只放有資料的類別。
# tradable=False：買了帶不走（稅、油、吃的），前端不列進套利機會。
CATEGORY_DEFS = [
    {"id": "electronics", "name": "3C／家電", "icon": "device"},
    {"id": "fuel", "name": "油價", "icon": "car", "tradable": False},
    {"id": "food", "name": "食品／零食／飲料", "icon": "cup", "tradable": False},
    {"id": "tax", "name": "稅", "icon": "receipt", "tradable": False},
    {"id": "car", "name": "車", "icon": "car"},
    {"id": "housing", "name": "房", "icon": "home", "tradable": False},
    {"id": "beauty", "name": "美妝／藥妝", "icon": "bottle"},
    {"id": "outdoor", "name": "潮流／戶外", "icon": "mountain"},
]
CATEGORY_IDS = tuple(c["id"] for c in CATEGORY_DEFS)

STALE_DAYS = 45          # 人工價格超過這麼多天沒查證 → 待更新（人工價格預定每月更新一次）
FX_DIFF_WARN_PCT = 2.0   # Frankfurter 與台銀牌告差超過 2% → notices 提醒
PENDING_MARK = "待確認"   # verified_by 寫這個的列不輸出
