"""清理：去掉標題裡的站名與分類標籤、正規化連結（去追蹤參數）。

清理結果寫進 items_clean 表，原始 items 表不動。
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .dates import utc_now
from .feed import repair_doubled_url

RULE_VERSION = 2

# 標題結尾的站名（「 | 分類 | 東洋経済オンライン」這種會把站名前面的分類一起去掉）。
SITE_SUFFIXES = (
    "東洋経済オンライン",
    "東洋経済",
    "Yahoo!ニュース",
    "Yahoo奇摩新聞",
    "中央社 CNA",
    "中央通訊社",
    "自由時報",
    "ETtoday新聞雲",
    "ETtoday 新聞雲",
    "公視新聞網",
    "中新网",
    "朝日新聞デジタル",
    "時事ドットコム",
)
_SEP = r"\s*[|｜]\s*"

# 標題開頭的分類標籤：[生活]、【國際】、（经济观察）、快訊／、Re: [問卦]
_LEAD_PATTERNS = (
    re.compile(r"^(?:Re|RE|Fw|FW)\s*:\s*"),
    re.compile(r"^\[([^\[\]]{1,8})\]\s*"),
    re.compile(r"^【([^【】]{1,8})】\s*"),
    re.compile(r"^（([^（）]{1,8})）\s*"),
    re.compile(r"^\(([^()]{1,8})\)\s*"),
    re.compile(r"^([^\s／/]{1,4})[／]\s*"),  # 快訊／、獨家／（只認全形斜線，避免吃掉 1/2 這種）
)
AD_LABELS = {"廣編", "广编", "廣告", "广告", "PR", "業配", "贊助", "赞助", "PR TIMES"}

# 要拿掉的追蹤參數：utm_* 一律拿掉；下面這些只有值是 rss 類時才拿掉，避免誤刪真正的參數。
_TRACKING_ALWAYS = {"fbclid", "gclid", "yclid", "mc_cid", "mc_eid", "spm"}
_TRACKING_IF_RSS = {"source", "m", "ref", "from", "feed", "src", "rss"}
_RSS_VALUES = {"rss", "rss2", "feed", "rdf", "atom"}


@dataclass(frozen=True)
class CleanTitle:
    title: str
    labels: tuple[str, ...]
    is_ad: bool


def _strip_site_suffix(title: str) -> str:
    parts = re.split(_SEP, title)
    if len(parts) < 2:
        return title
    last = parts[-1].strip()
    for suffix in SITE_SUFFIXES:
        # feed 有時把長標題截斷，站名只剩前半（例如「東洋経済オンライ」），前綴 4 字以上也算
        if last == suffix or (len(last) >= 4 and suffix.startswith(last)):
            # 第一段是真正的標題，中間是分類（例如「| ライフ |」）。
            return parts[0].strip()
    return title


def _strip_google_publisher(title: str) -> str:
    # Google ニュース的標題是「標題 - 媒體名」。只用在 Google News 來源。
    m = re.match(r"^(.*\S)\s+-\s+[^-]{1,40}$", title)
    return m.group(1) if m else title


def clean_title(title: str, source_id: str = "") -> CleanTitle:
    t = " ".join(unicodedata.normalize("NFC", title).split())
    t = _strip_site_suffix(t)
    if "news.google.com" in source_id:
        t = _strip_google_publisher(t)
    labels: list[str] = []
    changed = True
    while changed and t:
        changed = False
        for pat in _LEAD_PATTERNS:
            m = pat.match(t)
            if not m or m.end() >= len(t):  # 整個標題都是標籤時不要清成空的
                continue
            if m.groups():
                labels.append(m.group(1).strip())
            t = t[m.end():].lstrip()
            changed = True
            break
    is_ad = any(lab in AD_LABELS for lab in labels)
    return CleanTitle(title=t or title.strip(), labels=tuple(labels), is_ad=is_ad)


def normalize_url(link: str) -> str:
    link = repair_doubled_url(link.strip())
    parts = urlsplit(link)
    host = (parts.hostname or "").lower()
    netloc = host
    if parts.port and not ((parts.scheme == "http" and parts.port == 80) or (parts.scheme == "https" and parts.port == 443)):
        netloc = f"{host}:{parts.port}"
    kept = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        k = key.lower()
        if k.startswith("utm_") or k in _TRACKING_ALWAYS:
            continue
        if k in _TRACKING_IF_RSS and value.lower() in _RSS_VALUES:
            continue
        kept.append((key, value))
    return urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", urlencode(kept, doseq=True), ""))


SCHEMA = """
CREATE TABLE IF NOT EXISTS items_clean (
    item_id      INTEGER PRIMARY KEY REFERENCES items(id),
    clean_title  TEXT NOT NULL,
    labels_json  TEXT NOT NULL,
    is_ad        INTEGER NOT NULL DEFAULT 0,
    norm_link    TEXT NOT NULL,
    rule_version INTEGER NOT NULL,
    cleaned_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_items_clean_link ON items_clean (norm_link);
"""


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def clean_all(conn: sqlite3.Connection, now: str | None = None) -> int:
    """清理還沒清過（或規則版本較舊）的項目。回傳處理筆數。"""
    ensure_schema(conn)
    now = now or utc_now()
    rows = conn.execute(
        """SELECT i.id, i.title, i.link, i.source_id FROM items i
           LEFT JOIN items_clean c ON c.item_id = i.id
           WHERE c.item_id IS NULL OR c.rule_version < ?""",
        (RULE_VERSION,),
    ).fetchall()
    for r in rows:
        ct = clean_title(r["title"], r["source_id"])
        conn.execute(
            """INSERT INTO items_clean (item_id, clean_title, labels_json, is_ad, norm_link, rule_version, cleaned_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(item_id) DO UPDATE SET clean_title=excluded.clean_title,
                   labels_json=excluded.labels_json, is_ad=excluded.is_ad, norm_link=excluded.norm_link,
                   rule_version=excluded.rule_version, cleaned_at=excluded.cleaned_at""",
            (r["id"], ct.title, json.dumps(list(ct.labels), ensure_ascii=False), int(ct.is_ad),
             normalize_url(r["link"]), RULE_VERSION, now),
        )
    conn.commit()
    return len(rows)
