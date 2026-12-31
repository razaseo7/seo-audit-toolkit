from seo_audit_toolkit.crawler import analyze_site
from seo_audit_toolkit.reporting import render_html_report


def test_analyze_site_finds_duplicates_canonical_orphans_and_redirects():
    pages = [
        {"url": "https://example.com/", "final_url": "https://example.com/", "status_code": 200,
         "title": "Home", "meta_description": "Welcome", "canonical": "https://example.com/"},
        {"url": "https://example.com/a", "final_url": "https://example.com/a", "status_code": 200,
         "title": "Same title", "meta_description": "Same description", "canonical": None},
        {"url": "https://example.com/b", "final_url": "https://example.com/b", "status_code": 200,
         "title": "Same title", "meta_description": "Same description", "canonical": "https://other.test/b"},
        {"url": "https://example.com/old", "final_url": "https://example.com/new", "status_code": 200,
         "title": "Old", "meta_description": "Old page", "canonical": "https://example.com/new"},
    ]
    edges = [{"source": "https://example.com/", "target": "https://example.com/a"}]
    result = analyze_site(pages, edges, "https://example.com/")
    assert len(result["duplicate_titles"]) == 1
    assert len(result["duplicate_meta_descriptions"]) == 1
    assert {item["issue"] for item in result["canonical_issues"]} == {"missing_canonical", "cross_host_canonical"}
    assert "https://example.com/b" in result["orphan_pages"]
    assert result["redirects"][0]["final_url"] == "https://example.com/new"


def test_html_report_escapes_untrusted_content():
    report = {
        "start_url": "https://example.com/",
        "pages_crawled": 1,
        "pages": [{"url": "https://example.com/?q=<script>", "status_code": 200,
                   "title": "<script>alert(1)</script>", "meta_description": "", "h1_count": 1}],
        "site_analysis": {"duplicate_titles": [], "duplicate_meta_descriptions": [],
                          "canonical_issues": [], "orphan_pages": [], "redirects": []},
        "broken_internal_links": [],
    }
    html = render_html_report(report)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
