from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter

from .core import check_all, collect_urls


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="sitemap-health", description="Check every URL in a sitemap.")
    p.add_argument("sitemap", help="e.g. https://example.com/sitemap_index.xml")
    p.add_argument("-w", "--workers", type=int, default=8)
    p.add_argument("--timeout", type=float, default=15)
    p.add_argument("--slow-ms", type=int, default=2000)
    p.add_argument("--csv")
    p.add_argument("--json")
    p.add_argument("--limit", type=int, default=50_000)
    a = p.parse_args(argv)

    urls = collect_urls(a.sitemap, limit=a.limit)
    print(f"Found {len(urls)} URLs", file=sys.stderr)
    results = check_all(urls, a.workers, a.timeout,
                        progress=lambda i, n, r: print(f"\r{i}/{n}", end="", file=sys.stderr))
    print(file=sys.stderr)

    counts = Counter(r.category for r in results)
    slow = [r for r in results if r.ms > a.slow_ms and r.category == "ok"]
    for r in results:
        if r.category != "ok":
            print(f"{r.category.upper():9} {r.status or '-':>3}  {r.url}  {r.location or r.error}")
    print(f"\nok={counts['ok']} redirect={counts['redirect']} broken={counts['broken']} error={counts['error']} slow={len(slow)}")

    rows = [r.to_dict() for r in results]
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["url"])
            w.writeheader()
            w.writerows(rows)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2)
    return 1 if counts["broken"] or counts["error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
