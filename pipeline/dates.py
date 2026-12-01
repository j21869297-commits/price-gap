"""發布時間 → UTC。原字串另外保留。

沒寫時區的日期（例如 "2026/11/30 14:05"）會用該地區的時區解讀，並標記 tz_assumed=True，
因為那是推測，不是 feed 寫明的。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

REGION_TZ = {
    "JP": timezone(timedelta(hours=9)),
    "CN": timezone(timedelta(hours=8)),
    "TW": timezone(timedelta(hours=8)),
}

_FORMATS = (
    "%Y/%m/%d %H:%M:%S",
    "%Y/%m/%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y年%m月%d日 %H:%M:%S",
    "%Y年%m月%d日 %H:%M",
    "%Y年%m月%d日%H:%M",
)


def _parse(raw: str) -> datetime | None:
    s = " ".join(raw.split())
    try:
        dt = parsedate_to_datetime(s)  # RFC 822 / 2822（RSS 2.0）
        if dt is not None:
            return dt
    except (TypeError, ValueError, IndexError):
        pass
    try:
        return datetime.fromisoformat(s)  # ISO 8601（Atom、dc:date）
    except ValueError:
        pass
    for fmt in _FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_utc(raw: str | None, region: str) -> tuple[str | None, bool]:
    """回傳 (UTC ISO 字串 'YYYY-MM-DDTHH:MM:SSZ' 或 None, 時區是否為推測)。"""
    if not raw or not raw.strip():
        return None, False
    dt = _parse(raw)
    if dt is None:
        return None, False
    assumed = False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=REGION_TZ.get(region, timezone.utc))
        assumed = True
    return format_utc(dt), assumed


def utc_now() -> str:
    return format_utc(datetime.now(timezone.utc))
