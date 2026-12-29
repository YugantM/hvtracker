#!/usr/bin/env python3
"""Write index_prune.txt: the templated pages that earned no search demand.

Core-update recovery (December 2026). From 29 Nov 2026 Google stopped showing
the site for almost every query while Bing and DuckDuckGo held steady, pages
stayed indexed and nothing had been deployed for 8 days: a site-wide quality
demotion in the December 2026 core update. Google's helpful-content guidance
says a site with a relatively high share of unhelpful content underperforms as
a whole, and that removing it can help the rest rank. In the 90 days before the
drop, 1,514 of the 2,387 templated pages in the sitemap earned under 10
impressions and no click at all.

fetch_and_build.py serves every path in this file `noindex, follow` and, after
SEO_PRUNE_SITEMAP_UNTIL, leaves it out of the sitemap. Pages stay live for
readers, internal links and machine clients. The list is frozen evidence, not
a daily rule: a pruned page can't earn impressions, so re-running this script
later would only ever add to it. To restore a page, delete its line.

Rule, per page in the live sitemap (only the templated sections below):
  prune if impressions < MIN_IMPRESSIONS and clicks == 0 in WINDOW
  except /agents/ profiles missing from --listed-before (listed too recently
  to judge; batches 3-6 went live from 9 Oct to 10 Nov).
Restored by hand on 29 Dec 2026, before the first deploy: noindex also removes a
page from Bing and DuckDuckGo, which the rule above can't see. 39 listed pages
had at least one engaged visit from a non-Google search engine in GA4 (29 Aug to
28 Dec; /compare/hindsight-vs-openviking/ alone had 41), and /agents/tidb/ got a
Google click after WINDOW. Compare pairs with such visits also went into
compare_sitemap_allow.txt, since a pair missing there is noindexed too. Do the
same check before any later re-run.

Hand-written posts (blog_static/), category, use-case and static pages are never
eligible. Weekly trust-snapshot posts are noindexed by their template instead.

    uv run --with google-api-python-client --with google-auth \\
        python scripts/build_index_prune.py \\
        --listed-before ~/hv_marketing/data/indexing-2026-10-01/sitemap-2026-10-04.xml

Needs the GSC service-account key: GOOGLE_APPLICATION_CREDENTIALS or
~/.config/hvtracker/google-sa.json.
"""
from __future__ import annotations

import argparse
import os
import re
import urllib.request
from pathlib import Path

SITE = "https://hvtracker.net/"
KEY = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS",
                     str(Path.home() / ".config/hvtracker/google-sa.json"))
OUT = Path(__file__).resolve().parent.parent / "index_prune.txt"
# 90 days that end the day before the demotion became visible (28 Nov).
WINDOW = ("2026-08-29", "2026-11-27")
MIN_IMPRESSIONS = 10
# Templated sections only. Category comparison posts are /blog/<cat>-top-agents/.
ELIGIBLE = re.compile(r"^/(agents|compare|org|ecosystem)/[^/]+/$|^/blog/[^/]+-top-agents/$")


def sitemap_paths(xml: str) -> list[str]:
    return [u[len(SITE) - 1:] for u in re.findall(r"<loc>([^<]+)</loc>", xml) if u.startswith(SITE)]


def prune_list(paths: list[str], demand: dict[str, tuple[int, int]], listed_before: set[str]) -> list[str]:
    """The eligible paths with too little demand to keep in the index.

    `demand` maps a path to (impressions, clicks) over WINDOW; a path Search
    Console never reported had none. `listed_before` is the set of paths in an
    older sitemap: a profile missing from it is too new to judge."""
    out = []
    for p in paths:
        if not ELIGIBLE.match(p):
            continue
        if p.startswith("/agents/") and p not in listed_before:
            continue
        impressions, clicks = demand.get(p, (0, 0))
        if impressions < MIN_IMPRESSIONS and clicks == 0:
            out.append(p)
    return sorted(out)


def gsc_demand() -> dict[str, tuple[int, int]]:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    creds = service_account.Credentials.from_service_account_file(
        KEY, scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    sc = build("searchconsole", "v1", credentials=creds, cache_discovery=False)
    demand, start_row = {}, 0
    while True:
        rows = sc.searchanalytics().query(siteUrl=SITE, body={
            "startDate": WINDOW[0], "endDate": WINDOW[1], "dimensions": ["page"],
            "rowLimit": 25000, "startRow": start_row}).execute().get("rows", [])
        for r in rows:
            url = r["keys"][0]
            if url.startswith(SITE):
                demand[url[len(SITE) - 1:]] = (int(r["impressions"]), int(r["clicks"]))
        if len(rows) < 25000:
            return demand
        start_row += 25000


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--listed-before", required=True, type=Path,
                    help="an older sitemap.xml; profiles missing from it are too new to judge")
    ap.add_argument("--sitemap", default=SITE + "sitemap.xml", help="current sitemap URL or file")
    args = ap.parse_args()
    if args.sitemap.startswith("http"):
        req = urllib.request.Request(args.sitemap, headers={"User-Agent": "Mozilla/5.0 hvtracker-prune"})
        xml = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    else:
        xml = Path(args.sitemap).read_text(encoding="utf-8")
    paths = sitemap_paths(xml)
    listed_before = set(sitemap_paths(args.listed_before.read_text(encoding="utf-8")))
    pruned = prune_list(paths, gsc_demand(), listed_before)
    OUT.write_text("\n".join(pruned) + "\n", encoding="utf-8")
    by_section: dict[str, int] = {}
    for p in pruned:
        by_section[p.split("/")[1]] = by_section.get(p.split("/")[1], 0) + 1
    print(f"{len(pruned)} of {len(paths)} sitemap paths pruned -> {OUT.name}: {by_section}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
