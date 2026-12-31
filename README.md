# SEO Audit Toolkit

A lightweight, open-source technical SEO checker for developers and site owners. It fetches a page and reports common on-page and technical signals without sending URLs or page content to a third-party service.

## Features

- HTTP status and final URL
- Page title and meta description checks
- Canonical URL detection
- Robots meta and X-Robots-Tag checks
- H1 count and heading outline
- Image `alt` coverage
- Internal and external link counts
- Basic Open Graph metadata
- JSON output for automation

## Requirements

- Python 3.10+
- No third-party runtime dependencies

## Install

```bash
python -m pip install .
```

## Usage

```bash
seo-audit https://example.com
seo-audit https://example.com --json report.json
```

Exit codes: `0` when the page is fetched and audited, `1` for a fetch or input error. Audit findings do not change the exit code.

## Development

```bash
python -m pip install -e '.[dev]'
python -m pytest
```

## Scope and limitations

This is a single-page diagnostic tool, not a full crawler or a substitute for search-engine testing. It does not guarantee rankings, validate every structured-data type, or determine whether a page is indexed. Use it only on websites you are authorized to access; respect robots.txt, rate limits, and site terms before running automated checks at scale.

## Contributing

Bug reports, tests, documentation improvements, and focused feature pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
