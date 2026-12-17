from __future__ import annotations

import gzip
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, asdict

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
UA = "sitemap-health-checker/1.0 (+https://github.com/rahmatanik/sitemap-health-checker)"


def fetch(url: str, timeout: float = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip" or url.endswith(".gz"):
            data = gzip.decompress(data)
        return data


def parse_sitemap(xml: bytes) -> tuple[list[str], list[str]]:
    """Return (page_urls, child_sitemap_urls)."""
    root = ET.fromstring(xml)
    tag = root.tag.replace(NS, "")
    locs = [el.text.strip() for el in root.iter(f"{NS}loc") if el.text]
    if tag == "sitemapindex":
        return [], locs
    return locs, []


def collect_urls(sitemap_url: str, fetcher=fetch, limit: int = 50_000) -> list[str]:
    pages: list[str] = []
    queue, seen = [sitemap_url], set()
    while queue and len(pages) < limit:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        urls, children = parse_sitemap(fetcher(sm))
        pages.extend(urls)
        queue.extend(children)
    return list(dict.fromkeys(pages))[:limit]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


@dataclass
class Result:
    url: str
    status: int
    ms: int
    location: str = ""
    error: str = ""

    @property
    def category(self) -> str:
        if self.error and not self.status:
            return "error"
        if 200 <= self.status < 300:
            return "ok"
        if 300 <= self.status < 400:
            return "redirect"
        return "broken"

    def to_dict(self) -> dict:
        return {**asdict(self), "category": self.category}


def check_url(url: str, timeout: float = 15) -> Result:
    start = time.perf_counter()
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with _opener.open(req, timeout=timeout) as r:
                return Result(url, r.status, int((time.perf_counter() - start) * 1000))
        except urllib.error.HTTPError as e:
            if e.code in (405, 501) and method == "HEAD":
                continue  # server doesn't support HEAD
            return Result(url, e.code, int((time.perf_counter() - start) * 1000), e.headers.get("Location", "") or "")
        except Exception as e:  # DNS, TLS, timeout...
            return Result(url, 0, int((time.perf_counter() - start) * 1000), error=f"{type(e).__name__}: {e}")
    return Result(url, 0, 0, error="unreachable")


def check_all(urls: list[str], workers: int = 8, timeout: float = 15, progress=None) -> list[Result]:
    results: list[Result] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, r in enumerate(pool.map(lambda u: check_url(u, timeout), urls), 1):
            results.append(r)
            if progress:
                progress(i, len(urls), r)
    return results
