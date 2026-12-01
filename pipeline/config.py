"""讀來源清單：CSV 的「已確認」RSS，加上 feeds.toml 的加減。"""

from __future__ import annotations

import csv
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from . import REGIONS

CONFIRMED = "已確認"


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Source:
    id: str
    region: str
    name: str
    rss_url: str
    origin: str  # "csv" 或 "config"


def _host(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def source_id(region: str, site_url: str) -> str:
    """CSV 來源的 id：地區小寫 + 網站網域（用網站網址，不用 RSS 網址，避免 feedburner 撞名）。"""
    host = _host(site_url)
    if not host:
        raise ConfigError(f"網址沒有網域：{site_url!r}")
    return f"{region.lower()}-{host}"


def read_csv_rows(csv_path: Path) -> list[dict[str, str]]:
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def _check_region(region: str, where: str) -> str:
    region = region.strip().upper()
    if region not in REGIONS:
        raise ConfigError(f"{where}：地區必須是 {'/'.join(REGIONS)}，收到 {region!r}")
    return region


def _check_url(url: str, where: str) -> str:
    if urlsplit(url).scheme not in ("http", "https"):
        raise ConfigError(f"{where}：RSS 網址要是 http(s)，收到 {url!r}")
    return url


def load_sources(csv_path: Path, config_path: Path | None = None) -> tuple[list[Source], list[str]]:
    """回傳 (來源清單, 警告訊息)。"""
    warnings: list[str] = []
    sources: list[Source] = []
    for row in read_csv_rows(csv_path):
        if row.get("rss_status") != CONFIRMED or not row.get("rss_url"):
            continue
        where = f"CSV「{row.get('name')}」"
        region = _check_region(row.get("region", ""), where)
        sources.append(
            Source(
                id=source_id(region, row.get("url") or row["rss_url"]),
                region=region,
                name=row.get("name") or row["rss_url"],
                rss_url=_check_url(row["rss_url"], where),
                origin="csv",
            )
        )

    if config_path is not None and config_path.exists():
        with open(config_path, "rb") as f:
            try:
                cfg = tomllib.load(f)
            except tomllib.TOMLDecodeError as e:
                raise ConfigError(f"{config_path.name} 格式錯誤：{e}") from e

        remove = cfg.get("remove", [])
        if not isinstance(remove, list):
            raise ConfigError("feeds.toml 的 remove 要是清單")
        known = {s.id for s in sources}
        for rid in remove:
            if rid not in known:
                warnings.append(f"feeds.toml 要移除的 {rid!r} 不在 CSV 已確認清單裡（略過）")
        sources = [s for s in sources if s.id not in set(remove)]

        for i, entry in enumerate(cfg.get("add", []), start=1):
            where = f"feeds.toml 第 {i} 個 [[add]]"
            missing = [k for k in ("id", "region", "name", "rss_url") if not str(entry.get(k, "")).strip()]
            if missing:
                raise ConfigError(f"{where} 缺少欄位：{', '.join(missing)}")
            sources.append(
                Source(
                    id=str(entry["id"]).strip(),
                    region=_check_region(str(entry["region"]), where),
                    name=str(entry["name"]).strip(),
                    rss_url=_check_url(str(entry["rss_url"]).strip(), where),
                    origin="config",
                )
            )

    seen: set[str] = set()
    for s in sources:
        if s.id in seen:
            raise ConfigError(f"來源 id 重複：{s.id}")
        seen.add(s.id)
    return sources, warnings
