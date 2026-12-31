"""Fetch and inspect a single HTML page using only the Python standard library."""
from __future__ import annotations

from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.meta: dict[str, str] = {}
        self.links: list[dict[str, str]] = []
        self.images: list[dict[str, str]] = []
        self.headings: list[dict[str, str]] = []
        self._heading_level: int | None = None
        self._heading_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            key = (values.get("name") or values.get("property") or "").lower()
            if key:
                self.meta[key] = values.get("content", "")
        elif tag == "link" and values.get("rel", "").lower() == "canonical":
            self.meta["canonical"] = values.get("href", "")
        elif tag == "a" and values.get("href"):
            self.links.append({"href": values["href"], "rel": values.get("rel", "")})
        elif tag == "img":
            self.images.append({"src": values.get("src", ""), "alt": values.get("alt", "")})
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._heading_level = int(tag[1])
            self._heading_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and self._heading_level is not None:
            self.headings.append({"level": self._heading_level, "text": " ".join("".join(self._heading_text).split())})
            self._heading_level = None
            self._heading_text = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self._heading_level is not None:
            self._heading_text.append(data)


def audit_html(html: str, page_url: str, status_code: int = 200, final_url: str | None = None,
               response_headers: dict[str, str] | None = None) -> dict:
    parser = PageParser()
    parser.feed(html)
    headers = {k.lower(): v for k, v in (response_headers or {}).items()}
    title = " ".join("".join(parser.title_parts).split())
    description = parser.meta.get("description", "").strip()
    robots = parser.meta.get("robots", "").strip()
    x_robots = headers.get("x-robots-tag", "")
    canonical = urljoin(final_url or page_url, parser.meta["canonical"]) if parser.meta.get("canonical") else None
    base = urlparse(final_url or page_url)
    internal = 0
    external = 0
    for item in parser.links:
        target = urlparse(urljoin(final_url or page_url, item["href"]))
        if target.scheme in {"http", "https"}:
            if target.netloc.lower() == base.netloc.lower():
                internal += 1
            else:
                external += 1
    missing_alt = sum(not image["alt"].strip() for image in parser.images)
    h1_count = sum(h["level"] == 1 for h in parser.headings)
    findings = []
    if not title:
        findings.append({"severity": "error", "code": "missing_title", "message": "Page title is missing."})
    elif len(title) > 60:
        findings.append({"severity": "warning", "code": "long_title", "message": "Title is longer than 60 characters."})
    if not description:
        findings.append({"severity": "warning", "code": "missing_description", "message": "Meta description is missing."})
    elif len(description) > 160:
        findings.append({"severity": "info", "code": "long_description", "message": "Meta description is longer than 160 characters."})
    if h1_count == 0:
        findings.append({"severity": "warning", "code": "missing_h1", "message": "No H1 heading was found."})
    elif h1_count > 1:
        findings.append({"severity": "info", "code": "multiple_h1", "message": "More than one H1 heading was found."})
    if missing_alt:
        findings.append({"severity": "warning", "code": "images_missing_alt", "message": f"{missing_alt} of {len(parser.images)} images have no alt text."})
    if robots and "noindex" in robots.lower() or x_robots and "noindex" in x_robots.lower():
        findings.append({"severity": "warning", "code": "noindex", "message": "A robots directive contains noindex."})
    if status_code >= 400:
        findings.append({"severity": "error", "code": "http_error", "message": f"Page returned HTTP {status_code}."})
    return {
        "url": page_url, "final_url": final_url or page_url, "status_code": status_code,
        "title": title, "title_length": len(title), "meta_description": description,
        "meta_description_length": len(description), "canonical": canonical,
        "meta_robots": robots or None, "x_robots_tag": x_robots or None,
        "headings": parser.headings, "h1_count": h1_count,
        "images_total": len(parser.images), "images_missing_alt": missing_alt,
        "internal_links": internal, "external_links": external,
        "open_graph": {k: v for k, v in parser.meta.items() if k.startswith("og:")},
        "findings": findings,
    }


def audit_url(url: str, timeout: int = 15, user_agent: str = "seo-audit-toolkit/0.1.0") -> dict:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Please provide a valid http:// or https:// URL.")
    request = Request(url, headers={"User-Agent": user_agent})
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read(2_000_000)
            charset = response.headers.get_content_charset() or "utf-8"
            html = body.decode(charset, errors="replace")
            headers = dict(response.headers.items())
            return audit_html(html, url, response.status, response.geturl(), headers)
    except HTTPError as exc:
        body = exc.read(2_000_000).decode("utf-8", errors="replace")
        return audit_html(body, url, exc.code, exc.geturl(), dict(exc.headers.items()))
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Could not fetch {url}: {exc}") from exc
