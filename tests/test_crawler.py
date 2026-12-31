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
