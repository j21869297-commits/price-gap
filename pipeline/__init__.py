"""info-gap 資料流程：抓三地公開 RSS，只存標題、連結、日期進 SQLite。"""

from pathlib import Path

__version__ = "0.1"

# 通用名稱，不放個人資料或 email。
USER_AGENT = f"info-gap/{__version__} (personal research)"
# robots.txt 比對用的產品名（RFC 9309 product token）。
ROBOTS_TOKEN = "info-gap"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB = DATA_DIR / "info-gap.sqlite"
DEFAULT_CSV = PROJECT_ROOT / "sources" / "news-sources.csv"
DEFAULT_CONFIG = Path(__file__).resolve().parent / "feeds.toml"

REGIONS = ("JP", "CN", "TW")
