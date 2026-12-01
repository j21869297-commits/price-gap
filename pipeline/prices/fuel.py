"""油價：台灣中油「主產品牌價」開放資料（XML WebService，data.gov.tw 6339）。

日本、中國大陸第一版沒有自動來源（資源エネルギー庁 robots.txt 回 403；国家发改委只有調價公告文字，還沒做成自動抓取），
有的話放在人工價格表（category=fuel，item_id 用下面的同一組 id）就會併進同一個品項。
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass

from ..dates import utc_now
from ..net import FetchError, PoliteClient, RobotsDisallowed

CPC_URL = "https://vipmbr.cpc.com.tw/cpcstn/listpricewebservice.asmx/getCPCMainProdListPrice"
CPC_HOME = "https://data.gov.tw/dataset/6339"
CPC_SOURCE = "台灣中油 主產品牌價（政府資料開放授權條款第 1 版）"
RETAIL_TYPE = "汽柴油零售"

# (item id, 中油產品名稱, 畫面名稱, 規格說明)
FUEL_ITEMS = [
    ("fuel-gasoline-regular", "92無鉛汽油", "汽油每公升（一般）",
     "台灣 92 無鉛；對應日本レギュラー、中國大陸 92 號"),
    ("fuel-gasoline-premium", "95無鉛汽油", "汽油每公升（高級）",
     "台灣 95 無鉛；對應日本ハイオク、中國大陸 95 號"),
    ("fuel-diesel", "超級柴油", "柴油每公升", "台灣超級柴油；對應日本軽油、中國大陸 0 號柴油"),
]
FUEL_NOTES = {
    "specDiff": "日本、中國大陸、台灣的辛烷值標示方法不同，只能當近似比較",
}


class FuelError(Exception):
    pass


@dataclass
class CpcPrice:
    product: str
    price: float
    unit: str
    effective: str  # YYYY-MM-DD


def _text(el: ET.Element, name: str) -> str:
    for child in el:
        if child.tag.split("}")[-1] == name:
            return (child.text or "").strip()
    return ""


def parse_cpc_xml(body: bytes) -> dict[str, CpcPrice]:
    """回傳 產品名稱 → 牌價（只取「汽柴油零售」、以公升計價的列）。"""
    upper = body.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise FuelError("中油回應含 DOCTYPE／ENTITY，不解析")
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        raise FuelError(f"中油回應不是有效的 XML：{e}") from None
    out: dict[str, CpcPrice] = {}
    for el in root.iter():
        if el.tag.split("}")[-1] != "tbTable":
            continue
        if _text(el, "型別名稱") != RETAIL_TYPE:
            continue
        unit = _text(el, "計價單位").replace(" ", "")
        if "公升" not in unit:
            continue
        name = _text(el, "產品名稱")
        try:
            price = float(_text(el, "參考牌價"))
        except ValueError:
            continue
        effective = _text(el, "牌價生效時間")[:10]
        if price <= 0 or len(effective) != 10:
            continue
        out[name] = CpcPrice(product=name, price=price, unit=unit, effective=effective)
    if not out:
        raise FuelError("中油回應裡找不到汽柴油零售牌價（格式可能改了）")
    return out


def cpc_items(prices: dict[str, CpcPrice], fetched_at: str) -> list[dict]:
    items = []
    for item_id, product, name, spec in FUEL_ITEMS:
        p = prices.get(product)
        if p is None:
            continue
        items.append({
            "id": item_id,
            "category": "fuel",
            "name": name,
            "spec": spec,
            "prices": {
                "jp": None,
                "cn": None,
                "tw": {
                    "amount": round(p.price, 2),
                    "currency": "TWD",
                    "tax": "included",  # 自營站零售牌價（貨物稅內含；零售標價依法含營業稅）
                    "source": f"{CPC_SOURCE}・{p.product}",
                    "url": CPC_HOME,
                    "date": p.effective,
                    "unit": p.unit,
                    "dataUrl": CPC_URL,
                    "fetchedAt": fetched_at,
                },
            },
            "notes": dict(FUEL_NOTES),
        })
    return items


def fetch_fuel(client: PoliteClient) -> list[dict]:
    try:
        resp = client.get(CPC_URL)
    except (RobotsDisallowed, FetchError, OSError) as e:
        raise FuelError(f"中油抓取失敗：{e}") from None
    if resp.status != 200:
        raise FuelError(f"中油回 HTTP {resp.status}")
    return cpc_items(parse_cpc_xml(resp.body), utc_now())
