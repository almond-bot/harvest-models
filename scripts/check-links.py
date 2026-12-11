#!/usr/bin/env python3
"""Check that every vendor link in the catalog still works, politely.

    python3 scripts/check-links.py                 # model files (main + variants): what Harvest downloads
    python3 scripts/check-links.py --pages         # also product pages, datasheets and purchase links
    python3 scripts/check-links.py --only stereolabs --json

Each URL gets one GET for its first kilobyte (``Range: bytes=0-1023``; the connection is closed
after 1 KB even when a server ignores the range, so nothing large is downloaded), at least
``--delay`` seconds apart per host (Belmetric 10 s, its robots.txt Crawl-delay; aifitlab 5 s).
A model link is

    ok        it answers 200/206 with a STEP (or, for zips, a zip) of the recorded size
    changed   it answers, but the size differs from size_bytes, or it is no longer a STEP/zip:
              Harvest will refuse the file until the pin is updated (re-run collect.py)
    blocked   401/403/429 or a bot-check page: Harvest tells the user to download it by hand
    dead      404/410, DNS failure, refused connection or timeout

Writes ``link-check.json`` (one row per URL) and prints a summary per vendor. Exit status 1 when
any model link is dead or changed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common  # noqa: E402
from common import ROOT, quote_url  # noqa: E402

USER_AGENT = "Harvest-catalog-link-check (+https://github.com/almond-bot/harvest)"
HOST_DELAY = {"belmetric.com": 10.0, "www.belmetric.com": 10.0, "aifitlab.com": 5.0}
OUT = ROOT / "link-check.json"


def targets(pages: bool, only: str | None) -> list[dict]:
    rows: dict[str, dict] = {}

    def add(url: str, kind: str, part: str, vendor: str, size: int | None = None, archive: bool = False):
        if not url or not url.startswith("http"):
            return
        r = rows.setdefault(url, {"url": url, "kind": kind, "parts": [], "vendor": vendor, "size_bytes": size,
                                  "archive": archive})
        if part not in r["parts"]:
            r["parts"].append(part)

    for t in common.part_tomls():
        rel = t.parent.relative_to(ROOT).as_posix()
        if only and only not in rel:
            continue
        d = tomllib.loads(t.read_text())
        p, m = d.get("part", {}), d.get("model", {})
        vendor = rel.split("/")[0]
        if m.get("url"):
            add(m["url"], "model", rel, vendor, None if m.get("archive_member") else m.get("size_bytes"),
                bool(m.get("archive_member")))
        members = m.get("extra_archive_members") or []
        for i, u in enumerate(m.get("extra_urls", []) or []):
            zipped = i < len(members) and bool(members[i])
            sizes = m.get("extra_size_bytes") or []
            add(u, "model", rel, vendor, None if zipped else (sizes[i] if i < len(sizes) else None), zipped)
        if pages:
            add(p.get("product_url", ""), "page", rel, vendor)
            add(d.get("datasheet", {}).get("url", ""), "datasheet", rel, vendor)
            for o in d.get("purchase", {}).get("options", []) or []:
                add(o.get("url", ""), "purchase", rel, o.get("vendor") or vendor)
    return list(rows.values())


def probe(url: str) -> dict:
    req = urllib.request.Request(quote_url(url), headers={"User-Agent": USER_AGENT, "Range": "bytes=0-1023",
                                                          "Accept": "*/*"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            head = r.read(1024)
            total = None
            cr = r.headers.get("Content-Range", "")
            m = re.search(r"/(\d+)$", cr)
            if m:
                total = int(m.group(1))
            elif r.status == 200 and r.headers.get("Content-Length"):
                total = int(r.headers["Content-Length"])
            return {"status": r.status, "final_url": r.geturl(), "total_bytes": total, "head": head,
                    "content_type": r.headers.get("Content-Type", ""), "etag": r.headers.get("ETag", ""),
                    "last_modified": r.headers.get("Last-Modified", ""), "ms": int((time.monotonic() - t0) * 1000)}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "error": f"HTTP {e.code}", "head": b"", "ms": int((time.monotonic() - t0) * 1000)}
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        return {"status": None, "error": f"{type(e).__name__}: {getattr(e, 'reason', e)}", "head": b"",
                "ms": int((time.monotonic() - t0) * 1000)}


def classify(t: dict, r: dict) -> str:
    st = r.get("status")
    head = (r.get("head") or b"").lstrip()
    html = head[:15].lower().startswith((b"<!doctype", b"<html")) or "text/html" in r.get("content_type", "")
    if st in (401, 403, 429):
        return "blocked"
    if st is None or st in (404, 410) or (st and st >= 400):
        return "dead"
    if t["kind"] != "model":
        return "ok"
    if t["archive"]:
        if not head.startswith(b"PK\x03\x04"):
            return "blocked" if html else "changed"
    elif not head[:12].upper().startswith(b"ISO-10303-21"):
        return "blocked" if html and re.search(rb"captcha|challenge|cloudflare|bot", head, re.I) else "changed"
    if t.get("size_bytes") and r.get("total_bytes") and r["total_bytes"] != t["size_bytes"]:
        return "changed"
    return "ok"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pages", action="store_true", help="also product pages, datasheets and purchase links")
    ap.add_argument("--only", help="only parts whose path contains this text")
    ap.add_argument("--delay", type=float, default=1.5, help="seconds between requests to one host (min 1)")
    ap.add_argument("--json", action="store_true", help="print the rows as JSON")
    args = ap.parse_args()
    delay = max(1.0, args.delay)
    todo = targets(args.pages, args.only)
    by_host: dict[str, deque] = defaultdict(deque)
    for t in todo:
        by_host[urllib.parse.urlsplit(t["url"]).netloc.lower()].append(t)
    last: dict[str, float] = {}
    results = []
    n = 0
    while any(by_host.values()):
        now = time.monotonic()
        ready = [(last.get(h, 0) + HOST_DELAY.get(h, delay), h) for h, q in by_host.items() if q]
        due, host = min(ready)
        if due > now:
            time.sleep(due - now)
        t = by_host[host].popleft()
        r = probe(t["url"])
        last[host] = time.monotonic()
        state = classify(t, r)
        n += 1
        row = {k: v for k, v in t.items()} | {k: v for k, v in r.items() if k != "head"} | {"state": state,
                                                                                            "host": host}
        results.append(row)
        print(f"[{n}/{len(todo)}] {state:8} {t['kind']:9} {r.get('status')}  {t['url'][:110]}", file=sys.stderr, flush=True)
    stamp = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    report = {"checked": stamp, "user_agent": USER_AGENT, "pages": args.pages, "rows": results}
    if not args.only:
        OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    summary: dict[tuple, dict] = defaultdict(lambda: defaultdict(int))
    for r in results:
        summary[(r["vendor"], r["kind"])][r["state"]] += 1
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        print(f"checked {len(results)} URL(s) at {stamp}")
        for (vendor, kind), counts in sorted(summary.items()):
            print(f"  {vendor:12} {kind:9} " + "  ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    bad = [r for r in results if r["kind"] == "model" and r["state"] in ("dead", "changed")]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
