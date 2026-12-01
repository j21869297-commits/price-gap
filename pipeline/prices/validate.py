"""人工 CSV 共用的檢查：網址、日期、讀 CSV。"""

from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path
from urllib.parse import urlsplit


class RowError(ValueError):
    """單一列不合格（帶行號的訊息由呼叫端組）。"""


def check_url(value: str) -> str:
    value = (value or "").strip()
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise RowError(f"url 必須是 http(s) 網址：{value!r}")
    return value


def parse_date(value: str, field: str, today: dt.date | None = None) -> dt.date:
    value = (value or "").strip()
    try:
        if len(value) != 10:
            raise ValueError
        d = dt.date.fromisoformat(value)
    except ValueError:
        raise RowError(f"{field} 要是 YYYY-MM-DD：{value!r}") from None
    if today is not None and d > today + dt.timedelta(days=1):
        raise RowError(f"{field} 在未來：{value}")
    return d


def read_csv(path: Path) -> list[tuple[int, dict[str, str]]]:
    """回傳 (行號, 欄位) 清單；行號從檔頭下一行算 2。全空白的列略過。"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = []
        for i, row in enumerate(reader, start=2):
            clean = {(k or "").strip(): (v or "").strip() for k, v in row.items() if k is not None}
            if any(clean.values()):
                rows.append((i, clean))
        return rows


def require_columns(path: Path, needed: tuple[str, ...]) -> None:
    with open(path, encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader(f), [])
    missing = [c for c in needed if c not in [h.strip() for h in header]]
    if missing:
        raise RowError(f"{path.name} 缺少欄位：{', '.join(missing)}")
