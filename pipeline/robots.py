"""robots.txt 解析（RFC 9309）：群組合併、* 與 $ 萬用字元、最長規則優先、平手時允許。

不用標準庫 urllib.robotparser，因為它是「第一條符合的規則優先」，
遇到「Allow: /」寫在「Disallow: /rss」前面時會誤判成允許。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import quote, unquote, urlsplit


@dataclass
class _Group:
    rules: list[tuple[bool, str]] = field(default_factory=list)  # (allow?, pattern)
    crawl_delay: float | None = None


@dataclass
class RobotsRules:
    """一個網站的 robots 結果。mode: "rules" / "allow_all" / "disallow_all"。"""

    mode: str = "allow_all"
    groups: dict[str, _Group] = field(default_factory=dict)
    note: str = ""

    @classmethod
    def allow_all(cls, note: str = "") -> "RobotsRules":
        return cls(mode="allow_all", note=note)

    @classmethod
    def disallow_all(cls, note: str = "") -> "RobotsRules":
        return cls(mode="disallow_all", note=note)

    @classmethod
    def parse(cls, text: str, note: str = "") -> "RobotsRules":
        groups: dict[str, _Group] = {}
        current: list[str] = []
        last_was_agent = False
        text = text.lstrip("﻿")  # 開頭有 BOM 時，第一行 User-agent 才認得到
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.strip().lower()
            value = value.strip()
            if key in ("user-agent", "useragent"):
                if not last_was_agent:
                    current = []
                agent = value.lower()
                current.append(agent)
                groups.setdefault(agent, _Group())
                last_was_agent = True
            elif key in ("allow", "disallow"):
                last_was_agent = False
                if not current or (key == "disallow" and value == ""):
                    continue
                pattern = normalize_pattern(value)
                for agent in current:
                    groups[agent].rules.append((key == "allow", pattern))
            elif key == "crawl-delay":
                last_was_agent = False
                try:
                    delay = float(value)
                except ValueError:
                    continue
                for agent in current:
                    groups[agent].crawl_delay = delay
        return cls(mode="rules", groups=groups, note=note)

    def _group_for(self, token: str) -> _Group | None:
        token = token.lower()
        for agent, group in self.groups.items():
            if agent.split("/", 1)[0].strip() == token:
                return group
        return self.groups.get("*")

    def crawl_delay(self, token: str) -> float | None:
        if self.mode != "rules":
            return None
        group = self._group_for(token)
        return group.crawl_delay if group else None

    def can_fetch(self, token: str, url: str) -> bool:
        if self.mode == "allow_all":
            return True
        if self.mode == "disallow_all":
            return False
        parts = urlsplit(url)
        path = parts.path or "/"
        if path == "/robots.txt":
            return True
        target = normalize_path(path + ("?" + parts.query if parts.query else ""))
        group = self._group_for(token)
        if group is None:
            return True
        best_len = -1
        best_allow = True
        for allow, pattern in group.rules:
            if _matches(pattern, target):
                length = len(pattern)
                if length > best_len or (length == best_len and allow):
                    best_len = length
                    best_allow = allow
        return best_allow


# 百分比編碼正規化：解開 %XX 後再統一編碼（大寫十六進位、非 ASCII 用 UTF-8），
# 讓「/新聞」「/%E6%96%B0%E8%81%9E」「/%e6%96%b0%e8%81%9e」比對結果一致。
_SAFE = "/?&=;:@!,'()+~-._"


def normalize_path(path: str) -> str:
    return quote(unquote(path), safe=_SAFE)


def normalize_pattern(pattern: str) -> str:
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    body = "*".join(normalize_path(piece) for piece in body.split("*"))
    body = re.sub(r"\*+", "*", body)  # 連續的 * 合併
    return body + ("$" if anchored else "")


def _matches(pattern: str, target: str) -> bool:
    """萬用字元比對（線性回溯，不用 regex，不會指數變慢）。沒有 $ 時是前綴比對。"""
    anchored = pattern.endswith("$")
    pat = pattern[:-1] if anchored else pattern + "*"
    p = t = 0
    star = -1
    mark = 0
    while t < len(target):
        if p < len(pat) and pat[p] != "*" and pat[p] == target[t]:
            p += 1
            t += 1
        elif p < len(pat) and pat[p] == "*":
            star = p
            mark = t
            p += 1
        elif star != -1:
            p = star + 1
            mark += 1
            t = mark
        else:
            return False
    while p < len(pat) and pat[p] == "*":
        p += 1
    return p == len(pat)
