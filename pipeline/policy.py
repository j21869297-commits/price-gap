"""哪些來源不能送進 claude CLI。

時事通信（jp-jiji.com）：robots.txt 點名擋 AI 爬蟲，本專案的做法是照常抓取與顯示，
但不送進 claude 比對。這裡用來源 id、來源名、連結三道檢查，任何一道命中都排除；
組 prompt 前再對每一則要送的項目檢查一次（assert_items_allowed）。

標記字串（jiji.com 等）只檢查 link 欄位，不檢查標題：標題本身可能合法引用「時事通信社」或網址。
"""

from __future__ import annotations

from typing import Iterable, Mapping
from urllib.parse import urlsplit

NO_CLAUDE_SOURCE_IDS = frozenset({"jp-jiji.com"})
NO_CLAUDE_HOSTS = ("jiji.com",)
NO_CLAUDE_NAME_MARKERS = ("時事通信", "時事ドットコム", "jiji")
NO_CLAUDE_LINK_MARKERS = ("jiji.com",)


class ExcludedSourceError(RuntimeError):
    """要送進 claude 的內容含有不可送的來源。呼叫端記成該批的錯誤，繼續下一批。"""


def _link_blocked(link: str) -> bool:
    if not link:
        return False
    host = (urlsplit(link).hostname or "").lower()
    if any(host == h or host.endswith("." + h) for h in NO_CLAUDE_HOSTS):
        return True
    lowered = link.lower()
    return any(m in lowered for m in NO_CLAUDE_LINK_MARKERS)


def claude_allowed(source_id: str, link: str = "", source_name: str = "") -> bool:
    if source_id in NO_CLAUDE_SOURCE_IDS:
        return False
    if _link_blocked(link):
        return False
    lowered = (source_name or "").lower()
    if lowered and any(m.lower() in lowered for m in NO_CLAUDE_NAME_MARKERS):
        return False
    return True


def assert_items_allowed(items: Iterable[Mapping]) -> None:
    """items：要送出的項目（需有 source_id，可有 link、source_name）。"""
    for it in items:
        if not claude_allowed(str(it.get("source_id", "")), str(it.get("link", "")), str(it.get("source_name", ""))):
            raise ExcludedSourceError(f"不可送進 claude 的項目：item {it.get('id')}（{it.get('source_id')}）")
