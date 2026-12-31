"""Command-line interface."""
import argparse
import json
import sys
from pathlib import Path

from .audit import audit_url


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a lightweight technical SEO audit on one URL.")
    parser.add_argument("url", help="Full page URL (http or https)")
    parser.add_argument("--json", metavar="FILE", help="Write the full report as JSON to FILE; use - for stdout")
    parser.add_argument("--timeout", type=int, default=15, help="Request timeout in seconds (default: 15)")
    args = parser.parse_args()
    try:
        report = audit_url(args.url, timeout=args.timeout)
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if args.json:
        rendered = json.dumps(report, indent=2, ensure_ascii=False)
        if args.json == "-":
            print(rendered)
        else:
            Path(args.json).write_text(rendered + "\n", encoding="utf-8")
            print(f"JSON report saved to {args.json}")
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
