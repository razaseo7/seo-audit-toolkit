"""Polite, same-host sitemap and internal-link crawler."""
from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from collections import deque
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from .audit import audit_html

USER_AGENT = "seo-audit-toolkit/0.2.0"


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def _clean_url(url: str) -> str:
    url, _fragment = urldefrag(url)
    parsed = urlparse(url)
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path or "/", parsed.params, parsed.query, ""))


def _fetch(url: str, timeout: int) -> tuple[int, str, str, dict[str, str]]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(2_000_000)
            charset = response.headers.get_content_charset() or "utf-8"
            return response.status, raw.decode(charset, errors="replace"), response.geturl(), dict(response.headers.items())
    except HTTPError as exc:
        raw = exc.read(2_000_000)
        return exc.code, raw.decode("utf-8", errors="replace"), exc.geturl(), dict(exc.headers.items())
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(str(exc)) from exc


def _same_host(url: str, root_host: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() == root_host.lower()


def _sitemap_locations(xml_text: str) -> tuple[list[str], list[str]]:
    root = ET.fromstring(xml_text)
    tag = root.tag.rsplit("}", 1)[-1].lower()
    locations = [node.text.strip() for node in root.iter() if node.tag.rsplit("}", 1)[-1].lower() == "loc" and node.text and node.text.strip()]
    return locations, (["index"] if tag == "sitemapindex" else [])


def crawl_site(start_url: str, max_pages: int = 100, timeout: int = 15, delay: float = 0.5) -> dict:
    """Crawl one host, respecting robots.txt, with bounded pages and a delay."""
    parsed_start = urlparse(start_url)
    if parsed_start.scheme not in {"http", "https"} or not parsed_start.netloc:
        raise ValueError("Please provide a valid http:// or https:// URL.")
    if max_pages < 1 or timeout < 1 or delay < 0:
        raise ValueError("max_pages and timeout must be positive; delay cannot be negative.")

    start_url = _clean_url(start_url)
    root_host = urlparse(start_url).netloc
    origin = f"{parsed_start.scheme}://{root_host}"
    robots_url = origin + "/robots.txt"
    robots = RobotFileParser()
    robots.set_url(robots_url)
    robots_status = None
    sitemap_urls: list[str] = []
    try:
        robots_status, robots_text, _final, _headers = _fetch(robots_url, timeout)
        if robots_status < 400:
            robots.parse(robots_text.splitlines())
            sitemap_urls.extend(robots.site_maps() or [])
        elif robots_status == 404:
            # A missing robots.txt means no published disallow rules were found.
            robots.parse(["User-agent: *", "Allow: /"])
        else:
            raise RuntimeError(f"robots.txt returned HTTP {robots_status}; crawl stopped.")
    except RuntimeError:
        # Do not assume permission when robots.txt cannot be reached.
        raise RuntimeError("Could not retrieve robots.txt; crawl stopped to avoid ignoring site rules.")

    sitemap_urls.append(origin + "/sitemap.xml")
    discovered: list[str] = []
    sitemap_errors: list[dict[str, str]] = []
    seen_sitemaps: set[str] = set()
    while sitemap_urls and len(discovered) < max_pages * 10:
        sitemap = sitemap_urls.pop(0)
        sitemap = _clean_url(sitemap)
        if sitemap in seen_sitemaps or not _same_host(sitemap, root_host):
            continue
        seen_sitemaps.add(sitemap)
        try:
            status, body, final_url, _headers = _fetch(sitemap, timeout)
            if status >= 400:
                sitemap_errors.append({"url": sitemap, "error": f"HTTP {status}"})
                continue
            locs, kinds = _sitemap_locations(body)
            if "index" in kinds:
                sitemap_urls.extend(locs)
            else:
                discovered.extend(u for u in locs if _same_host(u, root_host))
        except (RuntimeError, ET.ParseError) as exc:
            sitemap_errors.append({"url": sitemap, "error": str(exc)})

    queue = deque([start_url] + discovered)
    queued = set(queue)
    visited: set[str] = set()
    pages: list[dict] = []
    link_edges: list[dict[str, str]] = []
    crawl_errors: list[dict[str, str]] = []
    while queue and len(pages) < max_pages:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)
        if not robots.can_fetch(USER_AGENT, url):
            crawl_errors.append({"url": url, "error": "Blocked by robots.txt"})
            continue
        if delay:
            time.sleep(delay)
        try:
            status, html, final_url, headers = _fetch(url, timeout)
            report = audit_html(html, url, status, final_url, headers)
            report["content_type"] = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
            pages.append(report)
            parser = LinkParser()
            parser.feed(html)
            for href in parser.links:
                target = _clean_url(urljoin(final_url, href))
                if _same_host(target, root_host):
                    link_edges.append({"source": url, "target": target})
                    if target not in queued and len(queued) < max_pages * 20:
                        queue.append(target)
                        queued.add(target)
        except (RuntimeError, ValueError) as exc:
            crawl_errors.append({"url": url, "error": str(exc)})

    status_by_url = {}
    for page in pages:
        status_by_url[_clean_url(page["url"])] = page["status_code"]
        status_by_url[_clean_url(page["final_url"])] = page["status_code"]
    broken_links = []
    for edge in link_edges:
        status = status_by_url.get(edge["target"])
        if status is not None and status >= 400:
            broken_links.append({**edge, "status_code": status})
        elif status is None and edge["target"] in visited:
            broken_links.append({**edge, "status_code": None, "error": "Could not fetch target"})
    return {
        "start_url": start_url,
        "robots_txt": {"url": robots_url, "http_status": robots_status},
        "sitemaps_checked": sorted(seen_sitemaps),
        "sitemap_errors": sitemap_errors,
        "pages_crawled": len(pages),
        "pages_limit": max_pages,
        "pages": pages,
        "internal_links_found": len(link_edges),
        "broken_internal_links": broken_links,
        "crawl_errors": crawl_errors,
        "truncated": bool(queue),
    }
