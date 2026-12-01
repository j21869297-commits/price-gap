"""禮貌抓取：先讀 robots.txt、每次請求至少間隔 2 秒、逾時 15 秒、通用 User-Agent。

轉址（3xx）不自動跟，自己一步一步跟，這樣每一站都會先查它的 robots.txt。
每一站（含第一個網址）都檢查：只能 http/https、不能 https→http 降級、不能指向私有或迴環 IP。
"""

from __future__ import annotations

import ipaddress
import socket
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urljoin, urlsplit

from . import ROBOTS_TOKEN, USER_AGENT
from .robots import RobotsRules

MIN_INTERVAL = 2.0
TIMEOUT = 15.0
MAX_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
REDIRECT_CODES = (301, 302, 303, 307, 308)
ALLOWED_SCHEMES = ("http", "https")


class RobotsDisallowed(Exception):
    pass


class FetchError(Exception):
    pass


@dataclass
class Response:
    status: int
    url: str
    body: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)  # key 一律小寫


Transport = Callable[[str, dict[str, str], float], Response]
Resolver = Callable[[str], list[str]]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None  # 不自動跟，交給 PoliteClient 處理


def _ssl_context() -> ssl.SSLContext:
    """照常驗證憑證鏈與網域名稱；只關掉 Python 3.13 起預設的 X509 嚴格模式。

    嚴格模式會拒絕少了 Subject Key Identifier 等擴充欄位的憑證（例：公視 news.pts.org.tw），
    但瀏覽器接受這種憑證。關掉它不等於不驗證。
    """
    ctx = ssl.create_default_context()
    strict = getattr(ssl, "VERIFY_X509_STRICT", 0)
    if strict:
        ctx.verify_flags &= ~strict
    return ctx


def _build_opener(context: ssl.SSLContext) -> urllib.request.OpenerDirector:
    """只裝 HTTP / HTTPS 需要的 handler；沒有 File、FTP、Data，也不自動跟轉址。"""
    opener = urllib.request.OpenerDirector()
    for handler in (
        urllib.request.UnknownHandler(),          # 其他協定 → URLError
        urllib.request.HTTPHandler(),
        urllib.request.HTTPSHandler(context=context),
        urllib.request.HTTPDefaultErrorHandler(),  # 非 2xx → HTTPError（由下面接住）
        _NoRedirect(),
        urllib.request.HTTPErrorProcessor(),
    ):
        opener.add_handler(handler)
    return opener


_SSL_CONTEXT = _ssl_context()
_OPENER = _build_opener(_SSL_CONTEXT)


def _read_limited(fp) -> bytes:
    data = fp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise FetchError(f"回應超過 {MAX_BYTES // (1024 * 1024)} MB，放棄")
    return data


def urllib_transport(url: str, headers: dict[str, str], timeout: float) -> Response:
    """真正連網的那一層（只用標準庫）。測試會換成假的。"""
    if urlsplit(url).scheme not in ALLOWED_SCHEMES:
        raise FetchError(f"只抓 http/https：{url}")
    req = urllib.request.Request(url, headers=headers)
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            return Response(r.status, r.geturl(), _read_limited(r), {k.lower(): v for k, v in r.headers.items()})
    except urllib.error.HTTPError as e:
        try:
            body = _read_limited(e) if e.fp else b""
        except Exception:
            body = b""
        hdrs = {k.lower(): v for k, v in (e.headers or {}).items()}
        return Response(e.code, url, body, hdrs)


def system_resolver(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    return [info[4][0] for info in infos]


def _is_private(addr: str) -> bool:
    ip = ipaddress.ip_address(addr.split("%", 1)[0])
    return not ip.is_global


class PoliteClient:
    def __init__(
        self,
        transport: Transport = urllib_transport,
        user_agent: str = USER_AGENT,
        robots_token: str = ROBOTS_TOKEN,
        min_interval: float = MIN_INTERVAL,
        timeout: float = TIMEOUT,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        resolver: Resolver = system_resolver,
    ):
        self.transport = transport
        self.user_agent = user_agent
        self.robots_token = robots_token
        self.min_interval = min_interval
        self.timeout = timeout
        self.sleep = sleep
        self.clock = clock
        self.resolver = resolver
        self._last_request: float | None = None
        self._robots: dict[str, RobotsRules] = {}
        self.request_count = 0

    # --- 網址檢查 ---
    def check_url(self, url: str, previous: str | None = None) -> None:
        """不合規就丟 FetchError：非 http(s)、https→http 降級、私有/迴環 IP。"""
        parts = urlsplit(url)
        if parts.scheme not in ALLOWED_SCHEMES:
            raise FetchError(f"只抓 http/https，不跟這個網址：{url}")
        if previous is not None and urlsplit(previous).scheme == "https" and parts.scheme == "http":
            raise FetchError(f"拒絕 https→http 降級轉址：{previous} → {url}")
        host = parts.hostname
        if not host:
            raise FetchError(f"網址沒有主機名稱：{url}")
        if host.lower() == "localhost" or host.lower().endswith(".localhost"):
            raise FetchError(f"拒絕本機位址：{url}")
        try:
            addrs = [str(ipaddress.ip_address(host))]
        except ValueError:
            try:
                addrs = self.resolver(host)
            except OSError:
                return  # 解析不到：交給實際請求去報錯
        bad = [a for a in addrs if _is_private(a)]
        if bad:
            raise FetchError(f"拒絕私有或迴環 IP（{', '.join(bad)}）：{url}")

    @staticmethod
    def _next(current: str, resp: Response) -> str | None:
        if resp.status in REDIRECT_CODES and resp.headers.get("location"):
            return urljoin(current, resp.headers["location"])
        return None

    # --- 基本請求（含間隔） ---
    def _request(self, url: str, delay: float | None = None) -> Response:
        wait_for = max(self.min_interval, delay or 0.0)
        if self._last_request is not None:
            remaining = wait_for - (self.clock() - self._last_request)
            if remaining > 0:
                self.sleep(remaining)
        headers = {"User-Agent": self.user_agent, "Accept": "*/*"}
        try:
            return self.transport(url, headers, self.timeout)
        finally:
            self._last_request = self.clock()
            self.request_count += 1

    # --- robots.txt ---
    @staticmethod
    def _site(url: str) -> str:
        p = urlsplit(url)
        return f"{p.scheme}://{p.netloc}".lower()

    def robots_for(self, url: str) -> RobotsRules:
        site = self._site(url)
        if site not in self._robots:
            self._robots[site] = self._load_robots(site + "/robots.txt")
        return self._robots[site]

    def _load_robots(self, robots_url: str) -> RobotsRules:
        url = robots_url
        previous = None
        try:
            for _ in range(MAX_REDIRECTS + 1):
                self.check_url(url, previous)
                resp = self._request(url)
                nxt = self._next(url, resp)
                if nxt is None:
                    break
                previous, url = url, nxt
            else:
                return RobotsRules.disallow_all(f"robots.txt 轉址太多次（{robots_url}），保守視為不允許")
        except Exception as e:  # 連不上、逾時、轉址不合規
            return RobotsRules.disallow_all(f"讀不到 robots.txt（{type(e).__name__}: {e}），保守視為不允許")
        if 200 <= resp.status < 300:
            text = resp.body.decode("utf-8-sig", errors="replace")
            return RobotsRules.parse(text, note=f"robots.txt HTTP {resp.status}")
        if resp.status == 429:
            return RobotsRules.disallow_all("robots.txt HTTP 429（請求太頻繁），本次暫時視為不允許")
        if resp.status in (401, 403):
            return RobotsRules.disallow_all(f"robots.txt HTTP {resp.status}，視為不允許")
        if 400 <= resp.status < 500:
            return RobotsRules.allow_all(f"robots.txt HTTP {resp.status}（沒有 robots.txt），視為允許")
        return RobotsRules.disallow_all(f"robots.txt HTTP {resp.status}，保守視為不允許")

    def check_robots(self, url: str) -> tuple[bool, str]:
        rules = self.robots_for(url)
        allowed = rules.can_fetch(self.robots_token, url)
        return allowed, rules.note

    # --- 對外：抓一個網址 ---
    def get(self, url: str) -> Response:
        """先查網址與 robots，再抓；自己跟轉址（每一站都查）。

        robots 不允許 → RobotsDisallowed；網址不合規或轉址太多 → FetchError。
        """
        current, previous = url, None
        for _ in range(MAX_REDIRECTS + 1):
            self.check_url(current, previous)
            allowed, note = self.check_robots(current)
            if not allowed:
                raise RobotsDisallowed(f"robots.txt 不允許：{current}（{note}）")
            delay = self.robots_for(current).crawl_delay(self.robots_token)
            resp = self._request(current, delay=delay)
            nxt = self._next(current, resp)
            if nxt is None:
                return resp
            previous, current = current, nxt
        raise FetchError(f"轉址超過 {MAX_REDIRECTS} 次：{url}")
