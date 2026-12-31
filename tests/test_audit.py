from seo_audit_toolkit.audit import audit_html


def test_audit_reports_missing_metadata_and_h1():
    result = audit_html("<html><head></head><body><p>Hello</p></body></html>", "https://example.com")
    codes = {item["code"] for item in result["findings"]}
    assert "missing_title" in codes
    assert "missing_description" in codes
    assert "missing_h1" in codes


def test_audit_counts_links_images_and_headings():
    html = """<html><head><title>Example page</title>
    <meta name="description" content="A useful description">
    <link rel="canonical" href="/canonical"></head><body>
    <h1>Main</h1><h2>Section</h2><img src="a.png"><img src="b.png" alt="B">
    <a href="/about">About</a><a href="https://other.test/">Other</a></body></html>"""
    result = audit_html(html, "https://example.com/page")
    assert result["h1_count"] == 1
    assert result["images_total"] == 2
    assert result["images_missing_alt"] == 1
    assert result["internal_links"] == 1
    assert result["external_links"] == 1
    assert result["canonical"] == "https://example.com/canonical"
