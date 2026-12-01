"""READ-ONLY one-off (2026-12-01): does Keepa tell us Amazon's STOCK QUANTITY without the expensive offers calls?

Why: the user wants Kidoomi's Amazon-tab listings out of stock on OnBuy when the Amazon supplier holds fewer than
10 units. Our normal product request (stats, no buybox) carries no quantity at all - the sheet's Stock 5 is a
placeholder (keepa_client.DEFAULT_STOCK). This probe fetches a few ASINs with stats=90 and buybox=1 (3 tokens per
ASIN instead of 1) and prints every stats/product key that smells like stock or availability, so we can see
whether a buyBoxStock-style quantity actually comes back for our catalogue. Spends a few Keepa tokens, reads
nothing else, writes nothing.
Env: KEEPA_API_KEY (secret), ASINS (comma/space separated)."""
import json
import os
import re

import requests

ASINS = [a for a in re.split(r"[\s,;|]+", os.getenv("ASINS") or "") if a]
STOCKISH = re.compile(r"stock|avail|quantity|count", re.I)


def main():
    if not ASINS:
        raise SystemExit("no ASINS given")
    resp = requests.get("https://api.keepa.com/product", params={
        "key": os.environ["KEEPA_API_KEY"], "domain": 2, "asin": ",".join(ASINS),
        "stats": 90, "buybox": 1}, timeout=90)
    resp.raise_for_status()
    body = resp.json()
    print(f"tokensLeft {body.get('tokensLeft')} | tokensConsumed {body.get('tokensConsumed')}")
    for p in body.get("products") or []:
        stats = p.get("stats") or {}
        print(f"\n=== {p.get('asin')} | {str(p.get('title') or '')[:60]}")
        print("  availabilityAmazon:", p.get("availabilityAmazon"))
        print("  product keys matching stock/avail/quantity:",
              sorted(k for k in p if STOCKISH.search(k)))
        print("  stats keys matching stock/avail/quantity:",
              sorted(k for k in stats if STOCKISH.search(k)))
        for k in sorted(stats):
            if STOCKISH.search(k):
                print(f"    stats.{k} = {json.dumps(stats[k])[:200]}")
        for k in sorted(p):
            if STOCKISH.search(k) and k != "availabilityAmazon":
                print(f"    product.{k} = {json.dumps(p[k])[:200]}")
        bb = {k: stats[k] for k in sorted(stats) if k.lower().startswith("buybox")}
        print("  all buyBox* stats fields:")
        for k, v in bb.items():
            print(f"    {k} = {json.dumps(v)[:120]}")


if __name__ == "__main__":
    main()
