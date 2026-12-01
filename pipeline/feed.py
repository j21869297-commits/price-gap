"""解析 RSS / Atom，只取標題、連結、發布時間。不取全文、不取摘要。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit

import feedparser

from .dates import to_utc


class FeedError(Exception):
    pass


@dataclass(frozen=True)
class Item:
    title: str
    link: str
    published_raw: str | None
    published_utc: str | None
    tz_assumed: bool


@dataclass
class ParsedFeed:
    version: str  # 例如 rss20 / atom10 / rss10
    items: list[Item]
    skipped: int  # 沒連結或沒標題而略過的項目數
    warning: str = ""


_DOUBLED = re.compile(r"^https?://[^/?#]*?(https?://)", re.IGNORECASE)


def repair_doubled_url(link: str) -> str:
    """修 feed 裡「https://a.comhttps://a.com/x」這種重複網址。

    只處理第二個 http(s):// 緊接在網域裡（第一個 / ? # 之前）的情況；
    query 裡帶網址（例如 ?url=https://…）的正常連結不動。
    """
    while True:
        m = _DOUBLED.match(link)
        if not m:
            return link
        link = link[m.start(1):]


def normalize_link(link: str) -> str:
    """去頭尾空白、修重複網址、去掉 #片段；其他保持原樣（不去 query，避免把不同文章合併）。"""
    link = repair_doubled_url(link.strip())
    parts = urlsplit(link)
    if parts.fragment:
        link = urlunsplit(parts._replace(fragment=""))
    return link


def _raw_date(entry) -> str | None:
    # feedparser 會把 RSS pubDate / Atom published 放 published，dc:date / Atom updated 放 updated。
    for key in ("published", "updated", "created"):
        value = entry.get(key)
        if value:
            return str(value).strip()
    return None


def parse_feed(body: bytes, region: str) -> ParsedFeed:
    parsed = feedparser.parse(body)
    version = parsed.get("version") or ""
    entries = parsed.get("entries") or []
    if not version and not entries:
        reason = parsed.get("bozo_exception")
        raise FeedError(f"不是有效的 RSS/Atom（{type(reason).__name__ if reason else '沒有項目'}）")

    items: list[Item] = []
    skipped = 0
    for entry in entries:
        title = " ".join(str(entry.get("title") or "").split())
        link = normalize_link(str(entry.get("link") or ""))
        if not title or not link.startswith(("http://", "https://")):
            skipped += 1
            continue
        raw = _raw_date(entry)
        utc, assumed = to_utc(raw, region)
        items.append(Item(title=title, link=link, published_raw=raw, published_utc=utc, tz_assumed=assumed))

    warning = ""
    if parsed.get("bozo") and parsed.get("bozo_exception") is not None:
        warning = f"feed 格式有小問題：{type(parsed['bozo_exception']).__name__}"
    return ParsedFeed(version=version, items=items, skipped=skipped, warning=warning)
