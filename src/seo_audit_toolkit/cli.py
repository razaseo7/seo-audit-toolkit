"""Command-line interface."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .audit import audit_url
from .crawler import crawl_site
from .reporting import render_html_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a technical SEO audit on a URL or crawl a site.")
    parser.add_argument("url", help="Full page URL (http or https)")
    parser.add_argument("--crawl", action="store_true", help="Discover sitemap URLs and crawl internal links")
    parser.add_argument("--max-pages", type=int, default=100, help="Maximum pages to fetch in crawl mode (default: 100)")
    parser.add_argument("--delay", type=float, default=0.5, help="Seconds between page requests in crawl mode (default: 0.5)")
    parser.add_argument("--timeout", type=int, default=15, help="Request timeout in seconds (default: 15)")
    parser.add_argument("--json", metavar="FILE", help="Write full report as JSON; use - for stdout")
    parser.add_argument("--csv", metavar="FILE", help="In crawl mode, export crawled pages to CSV")
    parser.add_argument("--html", metavar="FILE", help="In crawl mode, write a standalone HTML report")
    args = parser.parse_args()
    try:
        report = crawl_site(args.url, max_pages=args.max_pages, timeout=args.timeout, delay=args.delay) if args.crawl else audit_url(args.url, timeout=args.timeout)
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if args.html and not args.crawl:
        print("--html requires --crawl", file=sys.stderr)
        return 1
    if args.json:
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        if args.json == "-":
            print(rendered)
        else:
            Path(args.json).write_text(rendered + "\n", encoding="utf-8")
            print(f"JSON report saved to {args.json}")
    elif args.crawl:
        analysis = report["site_analysis"]
        print(f"Site crawl: {report['start_url']}")
        print(f"Pages crawled: {report['pages_crawled']}/{report['pages_limit']}")
        print(f"Internal links found: {report['internal_links_found']}")
        print(f"Broken internal links: {len(report['broken_internal_links'])}")
        print(f"Duplicate titles: {len(analysis['duplicate_titles'])}")
        print(f"Duplicate meta descriptions: {len(analysis['duplicate_meta_descriptions'])}")
        print(f"Canonical issues: {len(analysis['canonical_issues'])}")
        print(f"Orphan pages: {len(analysis['orphan_pages'])}")
        print(f"Redirecting URLs: {len(analysis['redirects'])}")
        print(f"Crawl errors: {len(report['crawl_errors'])}")
        for item in report["broken_internal_links"]:
            print(f"- {item['source']} -> {item['target']} ({item.get('status_code') or item.get('error')})")
    else:
        print(f"SEO audit: {report['final_url']}")
        print(f"HTTP status: {report['status_code']}")
        print(f"Title ({report['title_length']} chars): {report['title'] or '(missing)'}")
        print(f"Meta description ({report['meta_description_length']} chars): {report['meta_description'] or '(missing)'}")
        print(f"H1 count: {report['h1_count']}")
        print(f"Images missing alt: {report['images_missing_alt']}/{report['images_total']}")
        print(f"Links: {report['internal_links']} internal, {report['external_links']} external")
        print(f"Findings: {len(report['findings'])}")
        for item in report["findings"]:
            print(f"- [{item['severity'].upper()}] {item['message']}")
    if args.csv:
        if not args.crawl:
            print("--csv requires --crawl", file=sys.stderr)
            return 1
        fields = ["url", "final_url", "status_code", "title", "title_length", "meta_description", "h1_count", "images_total", "images_missing_alt", "internal_links", "external_links"]
        with Path(args.csv).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(report["pages"])
        print(f"CSV report saved to {args.csv}")
    if args.html:
        Path(args.html).write_text(render_html_report(report), encoding="utf-8")
        print(f"HTML report saved to {args.html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
