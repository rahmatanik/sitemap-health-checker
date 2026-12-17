# sitemap-health-checker

[![CI](https://github.com/rahmatanik/sitemap-health-checker/actions/workflows/ci.yml/badge.svg)](https://github.com/rahmatanik/sitemap-health-checker/actions/workflows/ci.yml) ![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white) ![Stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue)

Point it at a `sitemap.xml` or `sitemap_index.xml` (Yoast, Rank Math, WooCommerce and most CMSs generate one)
and it checks every URL concurrently, reporting **broken pages, redirects, errors and slow responses**.
Great after a migration, theme change or URL restructure.

- Follows sitemap indexes recursively, supports `.xml.gz`
- `HEAD` first with automatic `GET` fallback for servers that reject `HEAD`
- Redirects are **reported, not followed**, so you can fix internal links to point at the final URL
- Thread pool concurrency, CSV/JSON export, non-zero exit code on failures (CI-friendly)

## Usage

```bash
pip install sitemap-health-checker
sitemap-health https://example.com/sitemap_index.xml -w 16 --csv report.csv

REDIRECT  301  https://example.com/old-offer   https://example.com/offer
BROKEN    404  https://example.com/product/discontinued
ok=412 redirect=7 broken=2 error=0 slow=5
```

Use it in GitHub Actions on a schedule to catch broken pages before customers do.

> Be polite: keep `--workers` modest on shared hosting and only crawl sites you own or manage.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT © Rahmat Ullah
