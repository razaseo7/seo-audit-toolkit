# SEO Audit Toolkit

A lightweight, open-source technical SEO checker for developers and site owners. It runs locally and does not send page content to a third-party service.

## Features

- Single-page on-page audit: title, meta description, canonical, robots, headings, image alt text and links
- Site crawl using XML sitemaps and discoverable internal links
- Duplicate title and meta description detection
- Missing, invalid and cross-host canonical checks
- Orphan page detection based on discovered internal links
- Redirect source-to-final URL reporting
- Internal broken-link detection (HTTP 4xx/5xx and fetch errors)
- Robots.txt permission checks before crawling
- Bounded crawl size, request timeout and configurable delay
- JSON, CSV and standalone HTML reports
- Python 3.10+; no third-party runtime dependencies

## Install

```bash
python -m pip install .
```

## Usage

Single page:

```bash
seo-audit https://example.com
seo-audit https://example.com --json page-report.json
```

Crawl a site (up to 100 pages by default):

```bash
seo-audit https://example.com --crawl
seo-audit https://example.com --crawl --max-pages 250 --delay 1 --json crawl-report.json
seo-audit https://example.com --crawl --csv pages.csv
seo-audit https://example.com --crawl --html seo-report.html
```

The crawler checks the site's robots.txt, reads sitemap locations where available, and discovers additional same-host links from crawled pages. It uses a sequential request loop and a default 0.5-second delay. Only crawl sites you are authorized to test, and keep limits respectful.

## Development

```bash
python -m pip install -e '.[dev]'
python -m pytest
```

## Scope and limitations

This is a lightweight diagnostic crawler, not a rendering browser or a replacement for Google Search Console. JavaScript-rendered links are not discovered. Orphan detection is limited to pages discovered through the sitemap or crawl. Redirect reporting records the requested URL and final URL exposed by the HTTP client; it does not yet enumerate every hop in a multi-redirect chain. Broken-link results are limited to URLs the crawl actually attempted; external links are counted in page audits but not fetched. robots.txt is a crawler convention, not access authorization. No ranking or indexing guarantees are made.

## Contributing

Bug reports, tests, documentation improvements, and focused pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
