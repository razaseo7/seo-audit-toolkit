from seo_audit_toolkit.crawler import _sitemap_locations, _clean_url, _same_host


def test_sitemap_urlset_parsing():
    xml = """<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url><loc>https://example.com/a</loc></url><url><loc>https://example.com/b</loc></url></urlset>"""
    urls, kinds = _sitemap_locations(xml)
    assert urls == ["https://example.com/a", "https://example.com/b"]
    assert kinds == []


def test_sitemap_index_detection():
    xml = """<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <sitemap><loc>https://example.com/sitemap-pages.xml</loc></sitemap></sitemapindex>"""
    urls, kinds = _sitemap_locations(xml)
    assert urls == ["https://example.com/sitemap-pages.xml"]
    assert kinds == ["index"]


def test_url_normalization_and_host_scope():
    assert _clean_url("https://EXAMPLE.com/a#section") == "https://example.com/a"
    assert _same_host("https://example.com/a", "example.com")
    assert not _same_host("https://other.test/a", "example.com")


def test_crawl_discovers_pages_and_flags_broken_internal_links(monkeypatch):
    from seo_audit_toolkit import crawler

    def fake_fetch(url, timeout):
        if url.endswith("/robots.txt"):
            return 200, "User-agent: *\\nAllow: /", url, {}
        if url.endswith("/sitemap.xml"):
            return 404, "", url, {}
        if url == "https://example.com/":
            html = '<html><head><title>Home</title></head><body><a href="/good">Good</a><a href="/missing">Missing</a></body></html>'
            return 200, html, url, {"Content-Type": "text/html"}
        if url == "https://example.com/good":
            return 200, "<html><head><title>Good</title></head></html>", url, {"Content-Type": "text/html"}
        if url == "https://example.com/missing":
            return 404, "<html><title>Missing</title></html>", url, {"Content-Type": "text/html"}
        raise AssertionError(url)

    monkeypatch.setattr(crawler, "_fetch", fake_fetch)
    result = crawler.crawl_site("https://example.com/", max_pages=10, delay=0)
    assert result["pages_crawled"] == 3
    assert len(result["broken_internal_links"]) == 1
    assert result["broken_internal_links"][0]["target"] == "https://example.com/missing"
    assert result["broken_internal_links"][0]["status_code"] == 404
